"""Scénarios de l'imprévu vers un feed (https://github.com/dascritch/machincast/issues/473), et de ses règles
(https://github.com/dascritch/machincast/issues/910).

Ceux des règles (breaking_rules.feature) se jouent sur des feeds et une grille en mémoire, sans PostgreSQL ; la fenêtre
s'ouvre seule, à l'horloge du scénario. Pour les autres, ils sont en base de test, et le plugin s'enregistre comme dans
MachinCast, au rôle du binaire. Machin player est imité par ce que le plugin lui demande, relire la grille, et la barre
d'état par ce qu'il y écrit.
"""

import io
import math
import re
import struct
import threading
import wave
from collections.abc import Iterator
from dataclasses import dataclass, field, replace
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from zoneinfo import ZoneInfo

import machincast_breaking_feed
import pytest
from breaking_doubles import Base, InMemoryBreakings, Scene, Stored, Stream
from machincast_breaking_feed.breaking import KEY, Feed
from machincast_breaking_feed.cleanup import Cleanup
from machincast_breaking_feed.window import BreakingWindow
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QMenu
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot
from tests.database_fixtures import configuration_test

from conftest import PLUGIN
from machincast import plugins
from machincast.clock import FixedClock
from machincast.plugins.manifest import read
from machincast.plugins.points import Points
from machincast.shared import grid
from machincast.shared.grid_postgres import current_grid

scenarios(
	str(PLUGIN / "tests" / "features" / "breaking_feed.feature"),
	str(PLUGIN / "tests" / "features" / "breaking_rules.feature"),
)

Connection = Any
PARIS = ZoneInfo("Europe/Paris")


def _moment(text: str) -> datetime:
	found = datetime.fromisoformat(text)
	return found.replace(tzinfo=PARIS)


@dataclass
class Context:
	clock: FixedClock = field(default_factory=lambda: FixedClock(datetime(2026, 12, 2, 11, tzinfo=PARIS)))
	memory: InMemoryBreakings = field(default_factory=InMemoryBreakings)
	base: Base | None = None
	"""La base de test, pour les scénarios dans MachinCast ; sans elle, le scénario se joue en mémoire."""
	feeds: dict[str, int] = field(default_factory=dict)
	"""L'identifiant de chaque feed du scénario, par son nom."""
	points: Points = field(default_factory=Points)
	window: BreakingWindow | None = None
	rereads: list[None] = field(default_factory=list)
	announcements: list[str] = field(default_factory=list)
	previews: list[int] = field(default_factory=list)
	cleanup: Cleanup | None = None
	server: ThreadingHTTPServer | None = None

	@property
	def scene(self) -> Scene:
		return (self.base) or (self.memory)


@pytest.fixture
def context(qtbot: QtBot) -> Iterator[Context]:
	found = Context()
	yield found
	if found.window is not None:
		found.window.close()
	found.points.close()
	if found.server is not None:
		found.server.shutdown()
		found.server.server_close()


def _requests(context: Context) -> Any:
	return (lambda: context.rereads.append(None), context.announcements.append, context.previews.append)


def _window(context: Context) -> BreakingWindow:
	assert context.window is not None
	return context.window


def _event(context: Context, name: str) -> Stored:
	(found,) = [event for event in context.scene.events() if event.name == name]
	return found


def _breaking(context: Context) -> Stored:
	(found,) = [event for event in context.scene.events() if event.priority == "breaking"]
	return found


def _add_feed(context: Context, name: str, address: str) -> None:
	context.feeds[name] = context.scene.add_feed(Feed(0, name, address, 5.0))


def _registered(context: Context, executable: str) -> None:
	"""Le plugin, enregistré comme dans ce binaire, sur la base de test à la place de celle de production."""
	configuration = configuration_test()
	database = replace(configuration.database, production=configuration.database.test)
	binary = plugins.Context("0.9", executable, replace(configuration, database=database), {}, {}, plugins.Live())
	machincast_breaking_feed.register(plugins.Plugin(read(PLUGIN), PLUGIN, binary, context.points))


# ─── Étant donné ───────────────────────────────────────────


@given(parsers.parse("l'horloge de l'imprévu au « {moment} »"))
def clock(context: Context, moment: str) -> None:
	context.clock = FixedClock(_moment(moment))


@given("la base de test")
def database(player_rights: Connection, context: Context) -> None:
	context.base = Base(player_rights)


@given("une base injoignable")
@when("la base devient injoignable")
def unreachable(context: Context) -> None:
	context.memory.reachable = False


@given("les événements :")
def events(context: Context, datatable: list[list[str]]) -> None:
	for name, priority, start, end in datatable[1:]:
		starts = None
		ends = None
		if start.strip() != "":
			starts = _moment(start.strip())
		if end.strip() != "":
			ends = _moment(end.strip())
		context.scene.add_event(Stored(0, name.strip(), None, priority.strip(), starts, ends, (), {}))


@given(parsers.parse("le feed « {feed} », suivi par le stream actif « {title} »"))
def feed(context: Context, feed: str, title: str) -> None:
	_add_feed(context, feed, f"https://flux.exemple/{len(feed)}")
	context.scene.add_stream(Stream(0, title, context.feeds[feed]))


@given(parsers.parse("le feed « {feed} », qu'aucun stream ne suit"))
def lone_feed(context: Context, feed: str) -> None:
	_add_feed(context, feed, f"https://flux.exemple/{len(feed)}")


@given(parsers.parse("le feed d'entrée audio « {feed} »"))
def input_feed(context: Context, feed: str) -> None:
	_add_feed(context, feed, "input:micro-studio")


@given("aucun feed en base")
def no_feed(context: Context) -> None:
	context.memory.clear_feeds()


def _test_sound() -> bytes:
	"""Cinq secondes de sinusoïde à 440 Hz, à -6 dB, en stéréo, en WAV."""
	frames = io.BytesIO()
	with wave.open(frames, "wb") as written:
		written.setnchannels(2)
		written.setsampwidth(2)
		written.setframerate(44100)
		samples = bytearray()
		for rank in range(44100 * 5):
			value = int(16384 * math.sin(2 * math.pi * 440 * rank / 44100))
			samples += struct.pack("<hh", value, value)
		written.writeframes(bytes(samples))
	return frames.getvalue()


@given(
	parsers.parse(
		"le feed « {feed} » diffuse un son de test, sur un serveur local, avec une mémoire tampon de {seconds:d} secondes"
	)
)
def local_stream(context: Context, feed: str, seconds: int) -> None:
	sound = _test_sound()

	class Handler(BaseHTTPRequestHandler):
		def do_GET(self) -> None:
			self.send_response(200)
			self.send_header("Content-Type", "audio/x-wav")
			self.send_header("Content-Length", str(len(sound)))
			self.end_headers()
			self.wfile.write(sound)

		def log_message(self, format: str, *args: object) -> None:
			return

	context.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
	threading.Thread(target=context.server.serve_forever, daemon=True).start()
	address = f"http://127.0.0.1:{context.server.server_address[1]}/direct.wav"
	context.memory.change_feed(Feed(context.feeds[feed], feed, address, float(seconds)))


def _add_breaking(context: Context, name: str, properties: dict[str, Any]) -> None:
	context.scene.add_event(Stored(0, name, None, "breaking", context.clock.now(), None, (), properties))


@given(parsers.parse("l'imprévu du plugin « {name} », sur le feed « {feed} »"))
def plugin_breaking(context: Context, name: str, feed: str) -> None:
	_add_breaking(context, name, {KEY: {"feed": context.feeds[feed]}})


@given(parsers.parse("l'imprévu « {name} », créé par une fiche"))
def card_breaking(context: Context, name: str) -> None:
	_add_breaking(context, name, {})


@given(parsers.parse("« {name} » supprimé"))
def deleted(context: Context, name: str) -> None:
	context.memory.delete_event(name)


# ─── Quand ─────────────────────────────────────────────────


@when(parsers.parse("le plugin de l'imprévu vers un feed s'enregistre dans « {executable} »"))
def register(context: Context, executable: str) -> None:
	_registered(context, executable)


@when(parsers.parse("je choisis « {entry} » dans le sous-menu « Couper », puis le feed « {feed} », et je valide"))
def cut_from_menu(context: Context, qtbot: QtBot, monkeypatch: pytest.MonkeyPatch, entry: str, feed: str) -> None:
	monkeypatch.setattr(machincast_breaking_feed, "SystemClock", lambda: context.clock)
	_registered(context, "Machin_interface")
	menu = QMenu()
	qtbot.addWidget(menu)
	modified_grid, announce, preview = _requests(context)
	data = {"menu": menu, "parent": None, "modified_grid": modified_grid, "announce": announce, "preview": preview}
	context.points.collect("interface.cut_menu", data)
	(action,) = menu.actions()
	assert action.text() == entry

	def fill() -> None:
		window = QApplication.activeModalWidget()
		assert isinstance(window, BreakingWindow)
		window.feed.setCurrentIndex(window.feed.findText(feed))
		window.confirm.click()

	QTimer.singleShot(0, fill)
	action.trigger()


@when("la fenêtre de l'imprévu vers un feed s'ouvre")
def open_window(context: Context, qtbot: QtBot) -> None:
	context.window = BreakingWindow(
		context.memory.opened, context.clock, configuration_test().audio, _requests(context)
	)
	qtbot.addWidget(context.window)
	context.window.show()


@when(parsers.parse("je choisis le feed « {name} »"))
def choose_feed(context: Context, name: str) -> None:
	choice = _window(context).feed
	index = choice.findText(name)
	assert index >= 0, name
	choice.setCurrentIndex(index)


@when(parsers.parse("je lui donne le titre public « {title} »"))
def public_title(context: Context, title: str) -> None:
	_window(context).public_name.setText(title)


@when("je ferme la fenêtre de l'imprévu")
def close_window(context: Context) -> None:
	_window(context).close()


@when("je clique sur « Pré-écoute » dans la fenêtre de l'imprévu")
def click_preview(context: Context) -> None:
	_window(context).preview_button.click()


def _told(context: Context, name: str) -> dict[str, Any]:
	"""Ce que Machin player dit d'un événement, au début et à la fin de son passage à l'antenne."""
	event = _event(context, name)
	return {"event": event.id, "name": name, "priority": event.priority, "instant": "2026-12-02T12:00:00+01:00"}


@when(
	parsers.re(
		r"Machin player dit (?:la fin de « (?P<ended>[^»]+) », puis )?"
		r"(?:le début de « (?P<started>[^»]+) »|l'arrêt de la diffusion)$"
	)
)
def player_tells(context: Context, ended: str | None, started: str | None) -> None:
	if context.cleanup is None:
		context.cleanup = Cleanup(context.memory.opened)
	if ended is not None:
		context.cleanup.event_stop(_told(context, ended))
	if started is None:
		context.cleanup.service_stop({"instant": "2026-12-02T12:00:00+01:00", "error": None})
	else:
		context.cleanup.event_start(_told(context, started))


@when(
	parsers.parse("le plugin, chargé dans Machin player, apprend la fin de « {ended} », puis le début de « {started} »")
)
def player_notifies(context: Context, ended: str, started: str) -> None:
	_registered(context, "Machin_player")
	context.points.notify("player.event_stop", _told(context, ended))
	context.points.notify("player.event_start", _told(context, started))
	context.points.close()


@when("je choisis de tenir l'antenne jusqu'à la prochaine émission")
def until_show(context: Context) -> None:
	_window(context).until_show.setChecked(True)


@when(parsers.re(r"je choisis de tenir l'antenne pendant (?P<hours>[\d,]+) heures?$"))
def during(context: Context, hours: str) -> None:
	window = _window(context)
	window.during.setChecked(True)
	window.hours.setValue(float(hours.replace(",", ".")))


@when("je choisis de tenir l'antenne jusqu'à la coupure du feed")
def until_cut(context: Context) -> None:
	_window(context).until_cut.setChecked(True)


@when("je valide l'imprévu")
def validate(context: Context) -> None:
	_window(context).cut()


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.re(r"il s'abonne seulement à ?(?P<points>.*)$"))
def subscribed(context: Context, points: str) -> None:
	found = set()
	for point in context.points.declared():
		if context.points.subscribers(point) != []:
			found.add(point)
	assert found == set(re.findall(r"« ([^»]*) »", points))


@then(parsers.re(r"elle propose les feeds (?P<names>«.+»)$"))
def feeds_offered(context: Context, names: str) -> None:
	choice = _window(context).feed
	shown = []
	for rank in range(choice.count()):
		shown.append(choice.itemText(rank))
	assert shown == re.findall(r"« ([^»]*) »", names)


@then(parsers.parse("elle propose de tenir l'antenne « {text} »"))
def show_offered(context: Context, text: str) -> None:
	window = _window(context)
	assert window.until_show.text() == text
	assert window.until_show.isEnabled()
	assert window.until_show.isChecked()


@then("elle ne demande pas de nom interne")
def no_name(context: Context) -> None:
	assert not hasattr(_window(context), "name")


@then(parsers.parse("le stream « {title} » suit le feed « {feed} », actif"))
def stream_created(context: Context, title: str, feed: str) -> None:
	(found,) = [stream for stream in context.scene.streams() if stream.title == title]
	assert found == Stream(found.id, title, context.feeds[feed], "active")


@then(parsers.re(r"les imprévus sont (?P<names>«.+»)$"))
def breaking_names(context: Context, names: str) -> None:
	found = [event.name for event in context.scene.events() if event.priority == "breaking"]
	assert found == re.findall(r"« ([^»]*) »", names)


@then(
	parsers.re(
		r"l'événement « (?P<name>[^»]+) » est un imprévu, du « (?P<start>[^»]+) »"
		r"(?: au « (?P<end>[^»]+) »|, sans fin), de liste « (?P<title>[^»]+) »$"
	)
)
def created(context: Context, name: str, start: str, end: str | None, title: str) -> None:
	expected_end = None
	if end is not None:
		expected_end = _moment(end)
	found = _event(context, name)
	assert (found.priority, found.start, found.end, found.titles) == (
		"breaking",
		_moment(start),
		expected_end,
		(title,),
	)


@then(parsers.parse("à « {moment} », l'événement à l'antenne est « {name} »"))
def on_air(context: Context, moment: str, name: str) -> None:
	events = context.memory.grid()
	if context.base is not None:
		events = current_grid(context.base.connection).grid()
	occurrence = grid.active_event(events, _moment(moment))
	assert occurrence is not None
	assert occurrence.event.name == name


@then(parsers.parse("il coupe un sonore du fil musical commencé au « {moment} »"))
def cuts(context: Context, moment: str) -> None:
	"""Machin player coupe net le sonore en cours pour l'événement qui a commencé après lui."""
	start = _breaking(context).start
	assert start is not None
	assert start > _moment(moment)


@then(parsers.re(r"(?:son titre public est « (?P<title>[^»]+) »|il n'a pas de titre public)$"))
def public_name(context: Context, title: str | None) -> None:
	assert _breaking(context).public_name == title


@then("son VU-mètre montre bientôt le son du feed")
def vu_meter(context: Context, qtbot: QtBot) -> None:
	meter = _window(context).vu_meter

	def heard() -> bool:
		return (len(meter.levels) == 2) and (max(meter.levels) > -40)

	qtbot.waitUntil(heard, timeout=10000)


@then(parsers.parse("sa mémoire tampon dit bientôt « {text} »"))
def buffer(context: Context, qtbot: QtBot, text: str) -> None:
	label = _window(context).buffer
	qtbot.waitUntil(lambda: label.text() == text, timeout=10000)


@then("elle n'écoute plus le feed")
def not_listening(context: Context) -> None:
	assert not _window(context).probe.listening()


@then(parsers.re(r"la pré-écoute du stream « (?P<title>[^»]+) » est demandée(?P<twice> deux fois)?$"))
def preview_asked(context: Context, title: str, twice: str | None) -> None:
	(stream,) = [stream.id for stream in context.scene.streams() if stream.title == title]
	expected = [stream]
	if twice is not None:
		expected = [stream, stream]
	assert context.previews == expected
	context.previews.clear()


@then("aucune pré-écoute n'est demandée")
def no_preview(context: Context) -> None:
	assert context.previews == []


@then(parsers.re(r"« (?P<name>[^»]+) » (?P<state>est|n'est pas) supprimé$"))
def deleted_state(context: Context, name: str, state: str) -> None:
	assert _event(context, name).deleted == (state == "est")


@then(parsers.parse("il est marqué comme un imprévu du plugin, sur le feed « {feed} »"))
def marked(context: Context, feed: str) -> None:
	assert _breaking(context).properties == {KEY: {"feed": context.feeds[feed]}}


@then("la fenêtre de l'imprévu reste ouverte")
def still_open(context: Context) -> None:
	assert _window(context).isVisible()


@then("rien n'est annoncé, ni la grille relue")
def nothing_said(context: Context) -> None:
	assert (context.announcements, context.rereads) == ([], [])


@then("Machin player a été prié de relire la grille")
def reread(context: Context) -> None:
	assert context.rereads == [None]


@then(parsers.parse("la barre d'état annonce « {text} »"))
def announced(context: Context, text: str) -> None:
	assert context.announcements == [text]


@then(parsers.parse("la fenêtre refuse : « {reason} »"))
def refused(context: Context, reason: str) -> None:
	assert _window(context).message.text() == reason


@then(parsers.parse("le bouton qui l'abandonne dit « {text} »"))
def cancel_says(context: Context, text: str) -> None:
	assert _window(context).cancel.text() == text


@then(parsers.parse("son bouton « {text} » est inactif"))
def button_disabled(context: Context, text: str) -> None:
	button = _window(context).confirm
	assert button.text() == text
	assert not button.isEnabled()


@then(parsers.parse("tenir l'antenne jusqu'à la prochaine émission est inactif, avec l'infobulle « {tooltip} »"))
def show_disabled(context: Context, tooltip: str) -> None:
	window = _window(context)
	assert not window.until_show.isEnabled()
	assert window.until_show.toolTip() == tooltip


@then(parsers.parse("elle tient l'antenne pendant {hours:d} heure, par défaut"))
def default_hours(context: Context, hours: int) -> None:
	window = _window(context)
	assert window.during.isChecked()
	assert window.hours.value() == hours
