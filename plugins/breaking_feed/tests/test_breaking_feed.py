"""Scénarios de l'imprévu vers un feed (https://github.com/dascritch/machincast/issues/473).

Les événements, les feeds et leurs streams sont en base de test ; la fenêtre s'ouvre seule, au rôle
machincast_interface, à l'horloge du scénario. Machin player est imité par ce que le plugin lui demande, relire la
grille, et la barre d'état par ce qu'il y écrit.
"""

import io
import json
import math
import re
import struct
import threading
import wave
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace
from typing import Any
from zoneinfo import ZoneInfo

import machincast_breaking_feed
import pytest
from machincast_breaking_feed.cleanup import Cleanup
from machincast_breaking_feed.window import BreakingWindow
from PySide6.QtWidgets import QMenu
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot
from tests.database_fixtures import configuration_test, sample_database_parameters

from conftest import PLUGIN
from machincast.clock import FixedClock
from machincast.database import Role, open_connection
from machincast.shared import grid

scenarios(str(PLUGIN / "tests" / "features" / "breaking_feed.feature"))

Connection = Any
PARIS = ZoneInfo("Europe/Paris")


def _moment(text: str) -> datetime:
	found = datetime.fromisoformat(text)
	return found.replace(tzinfo=PARIS)


@dataclass
class Context:
	clock: FixedClock = field(default_factory=lambda: FixedClock(datetime(2026, 12, 2, 11, tzinfo=PARIS)))
	points: list[str] = field(default_factory=list)
	menu: QMenu | None = None
	window: BreakingWindow | None = None
	connection: Connection | None = None
	rereads: list[None] = field(default_factory=list)
	announcements: list[str] = field(default_factory=list)
	previews: list[int] = field(default_factory=list)
	cleanup: Cleanup | None = None
	server: ThreadingHTTPServer | None = None


@pytest.fixture
def context(qtbot: QtBot) -> Iterator[Context]:
	found = Context()
	yield found
	if found.window is not None:
		found.window.close()
	if found.connection is not None:
		found.connection.close()
	if found.server is not None:
		found.server.shutdown()
		found.server.server_close()


def _connect() -> Connection:
	socket, database = sample_database_parameters()
	return open_connection(socket, database, Role.INTERFACE)


def _data(context: Context, menu: QMenu) -> dict[str, Any]:
	if context.connection is None:
		context.connection = _connect()
	return {
		"menu": menu,
		"connection": context.connection,
		"parent": None,
		"modified_grid": lambda: context.rereads.append(None),
		"announce": context.announcements.append,
		"preview": context.previews.append,
	}


def _window(context: Context) -> BreakingWindow:
	assert context.window is not None
	return context.window


def _identifier(connection: Connection, table: str, column: str, name: str) -> int:
	found = connection.execute(f"SELECT id FROM {table} WHERE {column} = %s", (name,)).fetchone()
	assert found is not None, name
	return int(found[0])


# ─── Étant donné ───────────────────────────────────────────


@given(parsers.parse("l'horloge de l'imprévu au « {moment} »"))
def clock(context: Context, moment: str) -> None:
	context.clock = FixedClock(_moment(moment))


@given("les événements :")
def events(empty_database: Connection, datatable: list[list[str]]) -> None:
	for name, priority, start, end in datatable[1:]:
		starts = None
		ends = None
		if start.strip() != "":
			starts = _moment(start.strip())
		if end.strip() != "":
			ends = _moment(end.strip())
		empty_database.execute(
			"INSERT INTO events (internal_name, priority, starts_at, ends_at) VALUES (%s, %s, %s, %s)",
			(name.strip(), priority.strip(), starts, ends),
		)


def _feed(connection: Connection, name: str, address: str) -> int:
	found = connection.execute("INSERT INTO feeds (name, url) VALUES (%s, %s) RETURNING id", (name, address)).fetchone()
	return int(found[0])


@given(parsers.parse("le feed « {feed} », suivi par le stream actif « {title} »"))
def feed(empty_database: Connection, feed: str, title: str) -> None:
	identifier = _feed(empty_database, feed, f"https://flux.exemple/{len(feed)}")
	empty_database.execute(
		"INSERT INTO sounds (type, title, feed_id, state) VALUES ('stream', %s, %s, 'active')", (title, identifier)
	)


@given(parsers.parse("le feed « {feed} », qu'aucun stream ne suit"))
def lone_feed(empty_database: Connection, feed: str) -> None:
	_feed(empty_database, feed, f"https://flux.exemple/{len(feed)}")


@given(parsers.parse("le feed d'entrée audio « {feed} »"))
def input_feed(empty_database: Connection, feed: str) -> None:
	_feed(empty_database, feed, "input:micro-studio")


@given("aucun feed en base")
def no_feed(empty_database: Connection) -> None:
	empty_database.execute("DELETE FROM sounds WHERE feed_id IS NOT NULL")
	empty_database.execute("DELETE FROM feeds")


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
def local_stream(empty_database: Connection, context: Context, feed: str, seconds: int) -> None:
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
	empty_database.execute(
		"UPDATE feeds SET url = %s, buffer_duration = make_interval(secs => %s) WHERE name = %s",
		(address, seconds, feed),
	)


def _breaking(connection: Connection, name: str, properties: str) -> None:
	connection.execute(
		"INSERT INTO events (internal_name, priority, starts_at, properties) VALUES (%s, 'breaking', %s, %s::jsonb)",
		(name, datetime(2026, 12, 2, 11, tzinfo=PARIS), properties),
	)


@given(parsers.parse("l'imprévu du plugin « {name} », sur le feed « {feed} »"))
def plugin_breaking(player_rights: Connection, name: str, feed: str) -> None:
	identifier = _identifier(player_rights, "feeds", "name", feed)
	_breaking(player_rights, name, json.dumps({"breaking_feed": {"feed": identifier}}))


@given(parsers.parse("l'imprévu « {name} », créé par une fiche"))
def card_breaking(player_rights: Connection, name: str) -> None:
	_breaking(player_rights, name, "{}")


@given(parsers.parse("« {name} » supprimé"))
def deleted(empty_database: Connection, name: str) -> None:
	empty_database.execute("UPDATE events SET deleted_at = now() WHERE internal_name = %s", (name,))


# ─── Quand ─────────────────────────────────────────────────


class _Plugin:
	"""Un plugin chargé, qui note seulement ses abonnements."""

	def __init__(self, executable: str, noted: list[str]) -> None:
		self.context = SimpleNamespace(executable=executable, configuration=configuration_test())
		self.noted = noted

	def on(self, point: str, _function: Any) -> None:
		self.noted.append(point)


@when(parsers.parse("le plugin de l'imprévu vers un feed s'enregistre dans « {executable} »"))
def register(context: Context, executable: str) -> None:
	machincast_breaking_feed.register(_Plugin(executable, context.points))  # type: ignore[arg-type]


@when("le plugin ajoute son entrée au sous-menu « Couper »")
def add_entry(empty_database: Connection, context: Context, qtbot: QtBot) -> None:
	context.menu = QMenu()
	machincast_breaking_feed.cut_entry(_data(context, context.menu), context.clock, configuration_test().audio)


@when("la fenêtre de l'imprévu vers un feed s'ouvre")
def open_window(empty_database: Connection, context: Context, qtbot: QtBot) -> None:
	menu = QMenu()
	data = _data(context, menu)
	context.window = BreakingWindow(
		data["connection"],
		context.clock,
		configuration_test().audio,
		(data["modified_grid"], data["announce"], data["preview"]),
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


def _player_connect() -> Connection:
	socket, database = sample_database_parameters()
	return open_connection(socket, database, Role.PLAYBACK)


def _told(connection: Connection, name: str) -> dict[str, Any]:
	"""Ce que Machin player dit d'un événement, au début et à la fin de son passage à l'antenne."""
	found = connection.execute("SELECT id, priority::text FROM events WHERE internal_name = %s", (name,)).fetchone()
	assert found is not None, name
	return {"event": int(found[0]), "name": name, "priority": found[1], "instant": "2026-12-02T12:00:00+01:00"}


@when(
	parsers.re(
		r"Machin player dit (?:la fin de « (?P<ended>[^»]+) », puis )?"
		r"(?:le début de « (?P<started>[^»]+) »|l'arrêt de la diffusion)$"
	)
)
def player_tells(player_rights: Connection, context: Context, ended: str | None, started: str | None) -> None:
	if context.cleanup is None:
		context.cleanup = Cleanup(_player_connect)
	if ended is not None:
		context.cleanup.event_stop(_told(player_rights, ended))
	if started is None:
		context.cleanup.service_stop({"instant": "2026-12-02T12:00:00+01:00", "error": None})
	else:
		context.cleanup.event_start(_told(player_rights, started))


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
	assert context.points == re.findall(r"« ([^»]*) »", points)


@then(parsers.parse("le sous-menu a l'entrée « {text} »"))
def entry(context: Context, text: str) -> None:
	assert context.menu is not None
	texts = []
	for action in context.menu.actions():
		texts.append(action.text())
	assert texts == [text]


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
def stream_created(empty_database: Connection, title: str, feed: str) -> None:
	found = empty_database.execute(
		"SELECT s.state::text FROM sounds s JOIN feeds f ON f.id = s.feed_id WHERE s.title = %s AND f.name = %s",
		(title, feed),
	).fetchall()
	assert found == [("active",)]


@then(parsers.re(r"les imprévus en base sont (?P<names>«.+»)$"))
def breaking_names(empty_database: Connection, names: str) -> None:
	found = []
	for (name,) in empty_database.execute(
		"SELECT internal_name FROM events WHERE priority = 'breaking' ORDER BY id"
	).fetchall():
		found.append(str(name))
	assert found == re.findall(r"« ([^»]*) »", names)


@then(
	parsers.re(
		r"l'événement « (?P<name>[^»]+) » est un imprévu, du « (?P<start>[^»]+) »"
		r"(?: au « (?P<end>[^»]+) »|, sans fin), de liste « (?P<title>[^»]+) »$"
	)
)
def created(empty_database: Connection, name: str, start: str, end: str | None, title: str) -> None:
	found = empty_database.execute(
		"SELECT e.priority::text, e.starts_at, e.ends_at, e.recurrence_days, s.title FROM events e"
		" JOIN event_items i ON i.event_id = e.id JOIN sounds s ON s.id = i.sound_id WHERE e.internal_name = %s",
		(name,),
	).fetchall()
	expected_end = None
	if end is not None:
		expected_end = _moment(end)
	# Le type weekday[] n'est pas connu de psycopg : ses jours arrivent en texte.
	assert found == [("breaking", _moment(start), expected_end, "{}", title)], found


@then(parsers.parse("à « {moment} », l'événement à l'antenne est « {name} »"))
def on_air(empty_database: Connection, moment: str, name: str) -> None:
	occurrence = grid.active_event(grid.read_grid(empty_database), _moment(moment))
	assert occurrence is not None
	assert occurrence.event.name == name


@then(parsers.parse("il coupe un sonore du fil musical commencé au « {moment} »"))
def cuts(empty_database: Connection, context: Context, moment: str) -> None:
	"""Machin player coupe net le sonore en cours pour l'événement actif qui a commencé après lui."""
	occurrence = grid.active_event(grid.read_grid(empty_database), context.clock.now())
	assert (occurrence is not None) and (occurrence.start is not None)
	assert occurrence.event.priority is grid.Priority.BREAKING
	assert occurrence.start > grid.wall_hour(_moment(moment))


@then(parsers.re(r"(?:son titre public est « (?P<title>[^»]+) »|il n'a pas de titre public)$"))
def public_name(empty_database: Connection, title: str | None) -> None:
	found = empty_database.execute("SELECT public_name FROM events WHERE priority = 'breaking'").fetchall()
	assert found == [(title,)]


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
def preview_asked(empty_database: Connection, context: Context, title: str, twice: str | None) -> None:
	stream = _identifier(empty_database, "sounds", "title", title)
	expected = [stream]
	if twice is not None:
		expected = [stream, stream]
	assert context.previews == expected
	context.previews.clear()


@then(parsers.re(r"« (?P<name>[^»]+) » (?P<state>est|n'est pas) supprimé$"))
def deleted_state(empty_database: Connection, name: str, state: str) -> None:
	found = empty_database.execute("SELECT deleted_at FROM events WHERE internal_name = %s", (name,)).fetchone()
	assert found is not None
	assert (found[0] is not None) == (state == "est")


@then(parsers.parse("il est marqué comme un imprévu du plugin, sur le feed « {feed} »"))
def marked(empty_database: Connection, feed: str) -> None:
	found = empty_database.execute("SELECT properties FROM events WHERE priority = 'breaking'").fetchall()
	assert found == [({"breaking_feed": {"feed": _identifier(empty_database, "feeds", "name", feed)}},)]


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
