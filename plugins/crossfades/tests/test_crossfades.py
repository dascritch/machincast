"""Scénarios du plugin virtuel « crossfades » (https://github.com/dascritch/machincast/issues/1006).

Les étapes de la fenêtre et de ses menus sont dans tests/interface_steps.py. Le son est en mémoire (tests/doubles).
"""

from dataclasses import replace
from pathlib import Path

import psycopg
import pytest
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot
from tests.database_fixtures import configuration_test
from tests.interface_steps import Context, choose_in_menu, named_menu, tab_title, window
from tests.stream import SOUND_FILES

from machincast import plugins
from machincast.configuration import Plugins
from machincast.interface import columns
from machincast.interface.tab_manager import ACTIVE_TAB_KEY, TAB_KEY
from machincast.interface.transitions import TransitionScreen
from machincast.plugins.manifest import read

PLUGIN = Path(__file__).resolve().parents[1]
OPENING = "Ouvrir l'onglet Enchaînements"

scenarios(str(PLUGIN / "tests" / "features" / "crossfades_plugin.feature"))

Connection = psycopg.Connection[tuple[object, ...]]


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
	assert screen.playback is not None


@when("ce sonore est choisi pour l'entrant de l'onglet Enchaînements")
def chosen(interface: Context, sound: int, screen: TransitionScreen) -> None:
	interface.chosen_sounds = [sound]
	screen.incoming.choose.click()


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
	assert screen.playback is None


@then(parsers.parse("l'entrant propose « {first} », « {second} », « {third} »"))
def offered(screen: TransitionScreen, first: str, second: str, third: str) -> None:
	box = screen.incoming.settings
	assert [box.itemText(index) for index in range(box.count())] == [first, second, third]


@then(parsers.parse("le manifest du plugin « {name} » est virtuel"))
def virtual(name: str) -> None:
	manifest = read(PLUGIN)
	assert (manifest.name, manifest.virtual) == (name, True)
