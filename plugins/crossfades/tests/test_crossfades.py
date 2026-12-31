"""Scénarios du plugin virtuel « crossfades » (https://github.com/dascritch/machincast/issues/1006).

Les étapes de la fenêtre et de ses menus sont dans tests/interface_steps.py. Le son est en mémoire (tests/doubles).
"""

from dataclasses import dataclass, field, replace
from pathlib import Path

import psycopg
import pytest
import tomlkit
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot
from tests.database_fixtures import configuration_test
from tests.interface_steps import Context, choose_in_menu, named_menu, tab_title, window
from tests.stream import SOUND_FILES

from machincast import plugins
from machincast.configuration import Plugins
from machincast.interface import columns, dialogs
from machincast.interface.tab_manager import ACTIVE_TAB_KEY, TAB_KEY
from machincast.interface.transitions import TransitionScreen
from machincast.plugins.manifest import read
from machincast.shared.protocol import player_pb2 as contract

PLUGIN = Path(__file__).resolve().parents[1]
OPENING = "Ouvrir l'onglet Enchaînements"

scenarios(str(PLUGIN / "tests" / "features" / "crossfades_plugin.feature"))

Connection = psycopg.Connection[tuple[object, ...]]


@dataclass
class Asked:
	"""Ce qu'un enregistrement demande autour de lui."""

	before: str
	"""Le fichier de configuration d'avant."""
	player: list[contract.Request] = field(default_factory=list)
	system: list[str] = field(default_factory=list)
	"""Le mot de passe d'un administrateur, ou une commande de systemctl."""


def _identifier(database: Connection, query: str, *parameters: object) -> int:
	row = database.execute(query, parameters).fetchone()  # type: ignore[arg-type]
	assert row is not None
	return int(str(row[0]))


@pytest.fixture
def screen(interface: Context) -> TransitionScreen:
	"""L'onglet Enchaînements, ouvert s'il ne l'est pas."""
	choose_in_menu(interface, OPENING, "Affichage")
	(found,) = window(interface)._screens(TransitionScreen)
	return found


@given("le plugin « crossfades » est activé")
def enabled() -> None:
	"""La fenêtre s'ouvrira avec lui, en plus des plugins virtuels que tests/interface_steps.py active."""
	asked = Plugins(enabled=("crossfades",), directory=None, settings={})
	plugins.load(replace(configuration_test(), plugins=asked), "Machin_interface")


@given(parsers.parse("les onglets retenus « {key} »"))
def retained_tabs(key: str) -> None:
	settings = columns.settings()
	settings.setValue(TAB_KEY, [key])
	settings.setValue(ACTIVE_TAB_KEY, "on_air")


@given(parsers.parse("le fichier « {name} » en base"), target_fixture="sound")
def sound(empty_database: Connection, name: str) -> int:
	return _identifier(
		empty_database,
		"INSERT INTO sounds (type, location, title, state, duration) VALUES ('file', %s, %s, 'active', '1 s') RETURNING id",
		str(SOUND_FILES / name),
		name,
	)


@given(parsers.parse("la banque « {name} », qui lui impose un crossfade de début de {seconds:d} secondes"))
def imposing_bank(empty_database: Connection, sound: int, name: str, seconds: int) -> None:
	bank = _identifier(
		empty_database,
		"INSERT INTO banks (internal_name, mode, crossfade_start_rule, crossfade_start)"
		" VALUES (%s, 'random', 'forced', make_interval(secs => %s)) RETURNING id",
		name,
		seconds,
	)
	empty_database.execute("INSERT INTO bank_sounds (bank_id, sound_id, position) VALUES (%s, %s, 1)", (bank, sound))


@when("ce sonore se joue dans la fenêtre de pré-écoute")
def pre_listened(interface: Context, sound: int) -> None:
	opened = window(interface)
	opened._preview(sound)
	assert opened.preview is not None
	opened.preview.ui.playback.click()
	assert opened.preview.player.active()


@when("l'onglet Enchaînements, ouvert par le menu « Affichage », joue son enchaînement")
def listened(qtbot: QtBot, screen: TransitionScreen) -> None:
	qtbot.waitUntil(screen.listen.isEnabled)
	screen.listen.click()
	assert screen.player.active()


@when("l'onglet Enchaînements s'ouvre")
def opened_tab(interface: Context) -> None:
	choose_in_menu(interface, OPENING, "Affichage")


@when(parsers.parse("la sortie « {device} » est choisie dans la fenêtre de pré-écoute"))
def chosen_output(interface: Context, device: str) -> None:
	opened = window(interface)
	opened._preview(None)
	assert opened.preview is not None
	output = opened.preview.ui.output
	output.addItem(device, device)
	output.setCurrentIndex(output.findData(device))


@then(parsers.parse("l'enchaînement joue sur la sortie « {device} »"))
def plays_on(screen: TransitionScreen, device: str) -> None:
	assert (screen.player.active(), screen.player.device) == (True, device)


@when("ce sonore est choisi pour l'entrant de l'onglet Enchaînements")
def chosen(interface: Context, sound: int, screen: TransitionScreen) -> None:
	interface.chosen_sounds = [sound]
	screen.incoming.choose.click()


@when(
	parsers.parse(
		"un crossfade de début de {seconds:d} secondes est enregistré par défaut depuis l'onglet Enchaînements"
	),
	target_fixture="asked",
)
def saved_by_default(
	interface: Context, screen: TransitionScreen, seconds: int, monkeypatch: pytest.MonkeyPatch
) -> Asked:
	opened = window(interface)
	assert opened.configuration is not None
	asked = Asked(opened.configuration.read_text(encoding="utf-8"))

	def send(request: contract.Request) -> bool:
		asked.player.append(request)
		return True

	monkeypatch.setattr(opened.home.client, "send", send)
	monkeypatch.setattr(opened.administrator, "ask", lambda: asked.system.append("administrateur"))
	monkeypatch.setattr(opened.broadcast.control, "control", asked.system.append)
	monkeypatch.setattr(dialogs, "confirm_action", lambda *_arguments, **_options: True)
	screen.incoming.fields.side.fade.setChecked(True)
	screen.incoming.fields.side.duration.setValue(seconds * 10)
	screen.incoming.fields.menu.actions()[-1].trigger()
	return asked


def _entries(interface: Context) -> list[str]:
	return [action.text() for action in named_menu(interface, "Affichage").actions()]


@then(parsers.parse("le menu « Affichage » n'offre pas l'entrée « {entry} »"))
def does_not_offer(interface: Context, entry: str) -> None:
	assert entry not in _entries(interface)


@then(parsers.re(r"la fenêtre (?P<has>a un|n'a pas d')\s?onglet « (?P<title>[^»]+) »"))
def tab(interface: Context, has: str, title: str) -> None:
	tabs = window(interface).ui.tabs
	titles = [tab_title(tabs, index) for index in range(tabs.count())]
	assert (title in titles) is (has == "a un")


@then("la fenêtre de pré-écoute est arrêtée")
def pre_listen_halted(interface: Context) -> None:
	preview = window(interface).preview
	assert (preview is not None) and (not preview.player.active())


@then("l'onglet Enchaînements est arrêté")
def halted(screen: TransitionScreen) -> None:
	assert not screen.player.active()


@then(parsers.parse("l'entrant propose « {first} », « {second} », « {third} »"))
def offered(screen: TransitionScreen, first: str, second: str, third: str) -> None:
	box = screen.incoming.settings
	assert [box.itemText(index) for index in range(box.count())] == [first, second, third]


@then(
	parsers.parse(
		"le fichier de configuration donne un crossfade de début par défaut de {seconds:d} secondes, et garde le reste"
	)
)
def written_by_default(interface: Context, asked: Asked, seconds: int) -> None:
	configuration = window(interface).configuration
	assert configuration is not None
	before, after = tomlkit.parse(asked.before).unwrap(), tomlkit.parse(configuration.read_text("utf-8")).unwrap()
	crossfades = {**before.pop("crossfades", {}), "start": seconds}
	assert after.pop("crossfades") == crossfades
	assert after == before


@then(parsers.parse("Machin player a reçu la demande d'un crossfade de début par défaut de {seconds:d} secondes"))
def told_player(asked: Asked, seconds: int) -> None:
	(request,) = asked.player
	assert request.change_default_crossfades.start_seconds == seconds


@then("aucun administrateur n'est demandé, et systemctl n'est pas appelé")
def no_administrator(asked: Asked) -> None:
	assert asked.system == []


@then(parsers.parse("le manifest du plugin « {name} » est virtuel"))
def virtual(name: str) -> None:
	manifest = read(PLUGIN)
	assert (manifest.name, manifest.virtual) == (name, True)
