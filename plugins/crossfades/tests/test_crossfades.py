"""Scénarios du plugin virtuel « crossfades » (https://github.com/dascritch/machincast/issues/1006).

Les étapes de la fenêtre et de ses menus sont dans tests/interface_steps.py. Le son est en mémoire (tests/doubles).
"""

import json
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import cast

import psycopg
import pytest
import tomlkit
from PySide6.QtCore import QTimer
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QApplication, QPushButton
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot
from tests.database_fixtures import configuration_test, sample_database_parameters
from tests.interface_steps import Context, choose_in_menu, named_menu, tab_title, window
from tests.stream import SOUND_FILES

from machincast import plugins
from machincast.configuration import Plugins
from machincast.database import Role, open_connection
from machincast.interface import columns, dialogs, preferences
from machincast.interface.plays_repository import DisplayedPlay
from machincast.interface.plugins_page import Offered, PluginWindow
from machincast.interface.sound_card import SoundCard
from machincast.interface.state import DisplayedSound, PlaybackState
from machincast.interface.tab_manager import ACTIVE_TAB_KEY, TAB_KEY
from machincast.interface.timeline import Plan
from machincast.interface.transition_cues import TRY
from machincast.interface.transitions import TransitionScreen
from machincast.player.broadcast_types import read_parameters
from machincast.player.rundown import Choice
from machincast.plugins.manifest import read
from machincast.shared.protocol import player_pb2 as contract
from machincast.shared.protocol.reading import word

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
	row = database.execute(query, parameters).fetchone()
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
def imposing_bank(empty_database: Connection, sound: int, name: str, seconds: int) -> int:
	bank = _identifier(
		empty_database,
		"INSERT INTO banks (internal_name, mode, crossfade_start_rule, crossfade_start)"
		" VALUES (%s, 'random', 'forced', make_interval(secs => %s)) RETURNING id",
		name,
		seconds,
	)
	empty_database.execute("INSERT INTO bank_sounds (bank_id, sound_id, position) VALUES (%s, %s, 1)", (bank, sound))
	return bank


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


@when(parsers.re(r"ce sonore est choisi pour (?P<side>le sortant|l'entrant) de l'onglet Enchaînements"))
def chosen(interface: Context, sound: int, screen: TransitionScreen, side: str) -> None:
	interface.chosen_sounds = [sound]
	{"le sortant": screen.outgoing, "l'entrant": screen.incoming}[side].choose.click()


@when("la fiche de l'entrant est demandée")
def card_asked(screen: TransitionScreen) -> None:
	screen.incoming.card.click()


@given(parsers.parse("ce sonore dure {duration:d} secondes, dont {silence} seconde de silence détecté à la fin"))
def measured(empty_database: Connection, sound: int, duration: int, silence: str) -> None:
	empty_database.execute(
		"UPDATE sounds SET duration = make_interval(secs => %s), detected_end = make_interval(secs => %s) WHERE id = %s",
		(duration, float(silence.replace(",", ".")), sound),
	)


@when(
	parsers.parse(
		"ses réglages changent : lecture {playback}, silences {silences}, position {position}, fondu {duration}"
	)
)
def tried(screen: TransitionScreen, playback: str, silences: str, position: str, duration: str) -> None:
	fields = screen.outgoing.fields
	if playback != "inchangée":
		cut = float(playback.removeprefix("à ").removesuffix(" s").replace(",", "."))
		screen.outgoing.lane.dropped_slider.emit("end", cut)
	fields.silences.setChecked(silences == "retirés")
	if position != "inchangée":
		fields.side.position.setCurrentIndex(fields.side.position.findText(position))
	if duration != "inchangé":
		fields.side.duration.setValue(round(float(duration.replace(",", ".")) * 10))


@when("ils sont enregistrés pour ce sonore", target_fixture="tried_plan")
def saved(screen: TransitionScreen) -> Plan:
	"""Ce que la piste montrait avant l'enregistrement."""
	shown = screen.outgoing.plan
	screen.outgoing.fields.save.click()
	return shown


@then("Machin player coupe la lecture et place le fondu là où la piste les montrait")
def played_the_same(sound: int, screen: TransitionScreen, tried_plan: Plan) -> None:
	shown = tried_plan.placement()
	# read_parameters ne lit du choix que le sonore et sa banque.
	choice = cast(Choice, SimpleNamespace(sound=sound, bank=None))
	with open_connection(*sample_database_parameters(), Role.PLAYBACK) as connection:
		on_air = read_parameters(connection, choice, preferences.crossfades())
	assert (on_air.duration, on_air.offset) == (shown.duration, shown.offset)
	assert (on_air.start_crossfade, on_air.end_crossfade) == (shown.entry_fade, shown.output_fade)
	assert (on_air.departure_volume, on_air.arrival_volume) == (shown.departure, shown.arrival)
	assert screen.outgoing.plan.placement() == shown


@when(
	parsers.parse(
		"un crossfade de début de {seconds:d} secondes, qui recule « {rule} », est enregistré par défaut depuis l'onglet"
		" Enchaînements"
	),
	target_fixture="asked",
)
def saved_by_default(
	interface: Context, screen: TransitionScreen, seconds: int, rule: str, monkeypatch: pytest.MonkeyPatch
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
	recede = screen.incoming.fields.recede
	recede.setCurrentIndex(recede.findText(rule))
	screen.incoming.fields.save.click()
	return asked


# ─── Depuis l'onglet Antenne ───────────────────────────────


@given(
	parsers.parse("les fichiers « {first} », « {second} » et « {third} » en base, de 60 secondes"),
	target_fixture="sounds",
)
def three_files(empty_database: Connection, first: str, second: str, third: str) -> dict[str, int]:
	query = "INSERT INTO sounds (type, location, title, state, duration) VALUES ('file', %s, %s, 'active', '60 s') RETURNING id"
	path = str(SOUND_FILES / "sain.flac")
	return {title: _identifier(empty_database, query, f"{path}#{title}", title) for title in (first, second, third)}


@given(
	parsers.parse("la banque « {name} », qui impose à « {title} » un crossfade de début de {seconds:d} secondes"),
	target_fixture="banks",
)
def bank_of(empty_database: Connection, sounds: dict[str, int], name: str, title: str, seconds: int) -> dict[str, int]:
	return {name: imposing_bank(empty_database, sounds[title], name, seconds)}


@pytest.fixture
def banks() -> dict[str, int]:
	return {}


def _displayed(sounds: dict[str, int], title: str, bank: int | None = None) -> DisplayedSound:
	found = sounds.get(title, 99)
	return DisplayedSound(
		found, title not in sounds, None, title, None, None, None, 60.0, None, None, True, id_bank=bank
	)


@when(
	parsers.re(
		r"l'antenne joue « (?P<ongoing>[^»]+) », puis (« (?P<next>[^»]+) »|un stream)( par la banque « (?P<bank>[^»]+) »)?$"
	)
)
def on_air(
	interface: Context, sounds: dict[str, int], banks: dict[str, int], ongoing: str, next: str | None, bank: str | None
) -> None:
	state = PlaybackState(
		"broadcast", _displayed(sounds, ongoing), _displayed(sounds, (next) or ("stream"), banks.get(str(bank)))
	)
	home = window(interface).home
	# La connexion à Machin player, qui ne tourne pas, montrerait aussitôt une diffusion à l'arrêt.
	home.client.received_state.disconnect(home.show_state)
	# Sans événement en base, une invitation grise tout l'onglet.
	home.show_empty(empty=False)
	home.show_state(state)


@when(
	parsers.re(
		r"l'antenne, après « (?P<past>[^»]+) » déjà passé, prévoit « (?P<next>[^»]+) »( par la banque « (?P<bank>[^»]+) »,)?"
		r" puis « (?P<last>[^»]+) »$"
	)
)
def planned(
	interface: Context, sounds: dict[str, int], banks: dict[str, int], past: str, next: str, bank: str | None, last: str
) -> None:
	home = window(interface).home
	instant = datetime.fromisoformat("2026-12-31T10:00:00+01:00")
	home._plays = [
		DisplayedPlay(
			instant, instant, timedelta(0), None, past, None, None, None, True, sounds[past], location="/srv/un.flac"
		)
	]
	coming = (_displayed(sounds, next, banks.get(str(bank))), _displayed(sounds, last))
	home._show_upcoming(coming[0], coming[1:])


def _entry(interface: Context, title: str) -> QAction | None:
	"""« ⌤ crossfade » au clic droit sur la ligne de ce sonore."""
	home = window(interface).home
	column = [key for key, _title in home.AIRPLAY_COLUMNS].index("title")
	(row,) = [row for row in range(home.sounds_model.rowCount()) if home.sounds_model.item(row, column).text() == title]
	menu = home.sounds_menu(home.sounds_model.index(row, 0))
	assert menu is not None
	return next((action for action in menu.actions() if action.text() == TRY), None)


@when(parsers.parse("« ⌤ crossfade » est choisi au clic droit sur la ligne de « {title} »"))
def line_tried(interface: Context, title: str) -> None:
	entry = _entry(interface, title)
	assert entry is not None
	entry.trigger()


@then(parsers.parse("« ⌤ crossfade » est grisé au clic droit sur la ligne de « {title} » : « {reason} »"))
def line_refused(interface: Context, title: str, reason: str) -> None:
	entry = _entry(interface, title)
	assert (entry is not None) and (not entry.isEnabled())
	assert reason in entry.toolTip()


@when("le bouton « ⌤ crossfade » du bloc « Antenne » est cliqué")
def button_clicked(interface: Context) -> None:
	button = window(interface).home.ui.crossfade
	assert (button.text(), button.isVisibleTo(window(interface).home)) == (TRY, True)
	button.click()


@then(parsers.parse("le bouton « ⌤ crossfade » du bloc « Antenne » est grisé : « {reason} »"))
def button_refused(interface: Context, reason: str) -> None:
	button = window(interface).home.ui.crossfade
	assert not button.isEnabled()
	assert reason in button.toolTip()


@when("le VU-mètre de l'antenne est indisponible")
def without_meter(interface: Context) -> None:
	window(interface).home._grey_out("carte débranchée", action=False)


@then("le VU-mètre est grisé, et le bouton « ⌤ crossfade » du bloc « Antenne » reste actif")
def only_meter_greyed(interface: Context) -> None:
	home = window(interface).home
	assert (home.vu_meter.isEnabled(), home.ui.crossfade.isEnabled()) == (False, True)


@then(parsers.parse("ni le bloc « Antenne », ni le clic droit sur la ligne de « {title} » n'offrent « ⌤ crossfade »"))
def not_offered(interface: Context, title: str) -> None:
	home = window(interface).home
	assert not home.ui.crossfade.isVisibleTo(home)
	assert _entry(interface, title) is None


@then(parsers.re(r"(?P<side>le sortant|l'entrant) est « (?P<title>[^»]+) » avec « (?P<settings>.+) »$"))
def tried_with(screen: TransitionScreen, side: str, title: str, settings: str) -> None:
	track = {"le sortant": screen.outgoing, "l'entrant": screen.incoming}[side]
	assert (track.name.text(), track.settings.currentText()) == (title, settings)


# ─── Depuis la fiche d'un sonore ───────────────────────────


@given("un stream en base", target_fixture="sounds")
def stream(empty_database: Connection) -> dict[str, int]:
	query = (
		"INSERT INTO sounds (type, stream_url, state) VALUES ('stream', 'https://flux.exemple.test/a.mp3', 'active')"
	)
	return {"stream": _identifier(empty_database, query + " RETURNING id")}


def _open_card(interface: Context, sound: int | None) -> SoundCard:
	opened = window(interface)
	opened._open_card("sound", sound)
	card = opened.ui.tabs.currentWidget()
	assert isinstance(card, SoundCard)
	return card


@when(parsers.parse("la fiche du sonore « {title} » s'ouvre"), target_fixture="card")
def sound_card(interface: Context, sounds: dict[str, int], title: str) -> SoundCard:
	return _open_card(interface, sounds[title])


@when("la fiche du stream s'ouvre", target_fixture="card")
def stream_card(interface: Context, sounds: dict[str, int]) -> SoundCard:
	return _open_card(interface, sounds["stream"])


@when("la fiche d'un nouveau stream s'ouvre", target_fixture="card")
def new_stream_card(interface: Context) -> SoundCard:
	return _open_card(interface, None)


@when(parsers.parse("le titre de la fiche devient « {title} »"))
def edited_card(card: SoundCard, title: str) -> None:
	card.ui.title.setText(title)


@when("les modifications de la fiche sont annulées")
def cancelled_card(card: SoundCard) -> None:
	card.ui.cancel.click()


@when("le bouton « ⌤ crossfade » de la fiche est cliqué")
def card_clicked(card: SoundCard) -> None:
	assert (card.ui.crossfade.text(), card.ui.crossfade.isVisibleTo(card)) == (TRY, True)
	card.ui.crossfade.click()


@then(parsers.parse("le bouton « ⌤ crossfade » de la fiche est grisé : « {reason} »"))
def card_refused(card: SoundCard, reason: str) -> None:
	assert not card.ui.crossfade.isEnabled()
	assert reason in card.ui.crossfade.toolTip()


@then("le bouton « ⌤ crossfade » de la fiche est actif")
def card_offers(card: SoundCard) -> None:
	assert card.ui.crossfade.isEnabled()


@then("la fiche n'offre pas « ⌤ crossfade »")
def card_does_not_offer(card: SoundCard) -> None:
	assert not card.ui.crossfade.isVisibleTo(card)


def _plugin_window(interface: Context, name: str, act: Callable[[PluginWindow], None]) -> PluginWindow:
	"""La fenêtre de ce plugin, ouverte comme par le menu « Plugins », et ce qu'on y fait ; fermée ensuite."""
	shown: list[PluginWindow] = []

	def met() -> None:
		opened = QApplication.activeModalWidget()
		assert isinstance(opened, PluginWindow)
		shown.append(opened)
		try:
			act(opened)
		finally:
			opened.close()

	QTimer.singleShot(0, met)
	window(interface).open_plugin(Offered(name, name, "1.0", "", ()))
	return shown[0]


def _open_tab_button(opened: PluginWindow) -> QPushButton | None:
	return opened.findChild(QPushButton, "open_tab")


@when(parsers.re(r"l'onglet Enchaînements est (?P<state>fermé|ouvert, derrière l'antenne)$"))
def tab_before(interface: Context, state: str) -> None:
	if state != "fermé":
		choose_in_menu(interface, OPENING, "Affichage")
		window(interface).ui.tabs.setCurrentIndex(0)


@when(
	parsers.parse("je clique sur « {text} » dans la fenêtre du plugin « {name} »"), target_fixture="visible_after_click"
)
def clicked(interface: Context, text: str, name: str) -> list[bool]:
	"""La fenêtre du plugin est-elle encore visible après le clic ?"""
	visible: list[bool] = []

	def click(opened: PluginWindow) -> None:
		button = _open_tab_button(opened)
		assert (button is not None) and (button.text() == text)
		button.click()
		visible.append(opened.isVisible())

	_plugin_window(interface, name, click)
	return visible


@then("la fenêtre du plugin est fermée")
def plugin_window_closed(visible_after_click: list[bool]) -> None:
	assert visible_after_click == [False]


@then(parsers.parse("l'onglet « {title} », unique, est au premier plan"))
def in_front(interface: Context, title: str) -> None:
	tabs = window(interface).ui.tabs
	assert [tab_title(tabs, index) for index in range(tabs.count())].count(title) == 1
	assert tab_title(tabs, tabs.currentIndex()) == title


@then(parsers.parse("la fenêtre du plugin « {name} » n'a aucun bouton d'onglet"))
def without_button(interface: Context, name: str) -> None:
	found: list[QPushButton | None] = []
	_plugin_window(interface, name, lambda opened: found.append(_open_tab_button(opened)))
	assert found == [None]


@then(parsers.parse("en « {language} », le plugin s'appelle « {name} », et sa description cite l'onglet « {tab} »"))
def named(language: str, name: str, tab: str) -> None:
	manifest = json.loads((PLUGIN / "manifest.json").read_text(encoding="utf-8"))
	texts = manifest["l10n"][language]
	assert texts["name"] == name
	assert tab in texts.get("description", manifest["description"])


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
		"le fichier de configuration donne ce crossfade de {seconds:d} secondes, qui recule « {rule} », et garde le reste"
	)
)
def written_by_default(interface: Context, asked: Asked, seconds: int, rule: str) -> None:
	configuration = window(interface).configuration
	assert configuration is not None
	before, after = tomlkit.parse(asked.before).unwrap(), tomlkit.parse(configuration.read_text("utf-8")).unwrap()
	crossfades = {**before.pop("crossfades", {}), "start": seconds, "recede": rule}
	assert after.pop("crossfades") == crossfades
	assert after == before


@then(parsers.parse("Machin player a reçu la demande de ce crossfade de {seconds:d} secondes, qui recule « {rule} »"))
def told_player(asked: Asked, seconds: int, rule: str) -> None:
	(request,) = asked.player
	changed = request.change_default_crossfades
	assert (changed.start_seconds, word(contract.Recede, changed.recede)) == (seconds, rule)


@then("aucun administrateur n'est demandé, et systemctl n'est pas appelé")
def no_administrator(asked: Asked) -> None:
	assert asked.system == []


@then(parsers.parse("le manifest du plugin « {name} » est virtuel"))
def virtual(name: str) -> None:
	manifest = read(PLUGIN)
	assert (manifest.name, manifest.virtual) == (name, True)
