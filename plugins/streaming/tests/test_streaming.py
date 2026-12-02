"""Scénarios de la diffusion en stream (https://github.com/dascritch/machincast/issues/386).

Les destinations sont en base de test, vers un relais Icecast imité sur 127.0.0.1 (tests/relay.py). La station joue sur
la sortie factice de la configuration de test, dont le port de monitoring est un signal de test : aucun son ne part
du poste. Ses connexions vont à la base de test, jamais à celle de production.
"""

import json
import re
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from datetime import datetime
from types import SimpleNamespace
from typing import Any

import machincast_streaming
import pytest
from machincast_streaming.destinations import SCOPE, Destination, read_destinations, write_destinations
from machincast_streaming.streamer import Shared, Station
from machincast_streaming.window import (
	ACCOUNT_COLUMN,
	ADDRESS_COLUMN,
	NAME_COLUMN,
	StreamingWindow,
)
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot
from relay import Relay
from tests.database_fixtures import configuration_test, sample_database_parameters

from conftest import PLUGIN
from machincast.configuration import Audio
from machincast.database import Role, open_connection
from machincast.player.saving import record

scenarios(str(PLUGIN / "tests" / "features" / "streaming.feature"))

Connection = Any
KEY = "clé de test des secrets"
FORMATS = {"MP3": "mp3", "Ogg Vorbis": "ogg", "AAC": "aac"}
WAITING = 10.0
"""Secondes laissées au flux pour arriver."""


def _connect_as(role: Role) -> Connection:
	socket, database = sample_database_parameters()
	return open_connection(socket, database, role)


def _interface() -> Connection:
	return _connect_as(Role.INTERFACE)


@dataclass
class Context:
	relay: Relay | None = None
	password: str = ""
	station: Station | None = None
	audio: Audio | None = None
	retry: float = 5.0
	reload: float = 30.0
	points: list[str] = field(default_factory=list)
	window: StreamingWindow | None = None
	lines: list[Any] = field(default_factory=list)


@pytest.fixture
def context(qtbot: QtBot) -> Iterator[Context]:
	found = Context()
	yield found
	if found.station is not None:
		found.station.stop()
	if found.window is not None:
		found.window.close()
	if found.relay is not None:
		found.relay.close()


def _relay(context: Context) -> Relay:
	assert context.relay is not None
	return context.relay


def _soon(test: Callable[[], bool], delay: float = WAITING) -> bool:
	end = time.monotonic() + delay
	while time.monotonic() < end:
		if test():
			return True
		time.sleep(0.05)
	return test()


def _write(connection: Connection, destination: Destination) -> None:
	with connection.transaction():
		others = []
		for found in read_destinations(connection, KEY):
			if found.name != destination.name:
				others.append(found)
		write_destinations(connection, [*others, destination], KEY)


# ─── Étant donné ───────────────────────────────────────────


@given(parsers.parse("un relais Icecast imité, au mot de passe « {password} »"))
def relay_given(context: Context, password: str) -> None:
	context.relay = Relay()
	context.password = password


@given(
	parsers.re(
		r"la destination « (?P<name>[^»]+) », (?P<format_>MP3|Ogg Vorbis|AAC),"
		r" (?:en (?P<mode>CBR) à (?P<bitrate>\d+) kb/s|en (?P<vbr>VBR) jusqu'à (?P<maximum>\d+) kb/s|(?P<inactive>inactive)),"
		r" vers (?:le point « (?P<mount>[^»]+) » du relais|« (?P<address>[^»]+) »)$"
	)
)
def destination_given(
	empty_database: Connection,
	context: Context,
	name: str,
	format_: str,
	mode: str | None,
	bitrate: str | None,
	vbr: str | None,
	maximum: str | None,
	inactive: str | None,
	mount: str | None,
	address: str | None,
) -> None:
	if address is None:
		address = f"http://127.0.0.1:{_relay(context).port}{mount}"
	chosen_mode = "cbr"
	rate = 128
	if bitrate is not None:
		rate = int(bitrate)
	if (vbr is not None) and (maximum is not None):
		chosen_mode = "vbr"
		rate = int(maximum)
	destination = Destination(
		name, address, "source", context.password, FORMATS[format_], chosen_mode, rate, active=inactive is None
	)
	_write(empty_database, destination)


@given(parsers.parse("le relais refuse les sources, « {answer} »"))
def refusing(context: Context, answer: str) -> None:
	_relay(context).refusal = answer


@given("un nouvel essai de la destination toutes les 0,2 seconde")
def quick_retry(context: Context) -> None:
	context.retry = 0.2


@given("une relecture des destinations toutes les 0,2 seconde")
def quick_reload(context: Context) -> None:
	context.reload = 0.2


@given("l'antenne sur la sortie ALSA")
def alsa(context: Context) -> None:
	context.audio = Audio("alsa", "hw:0", "casque")


# ─── Quand ─────────────────────────────────────────────────


class _Plugin:
	"""Un plugin chargé, qui note seulement ses abonnements."""

	def __init__(self, executable: str, noted: list[str]) -> None:
		self.context = SimpleNamespace(executable=executable, configuration=configuration_test())
		self.noted = noted

	def on(self, point: str, _function: Any) -> None:
		self.noted.append(point)


@when(parsers.parse("le plugin de diffusion en stream s'enregistre dans « {executable} »"))
def register(context: Context, executable: str) -> None:
	machincast_streaming.register(_Plugin(executable, context.points))  # type: ignore[arg-type]


@when("la diffusion démarre")
def broadcast_starts(empty_database: Connection, context: Context) -> None:
	configuration = configuration_test()
	audio = (context.audio) or (configuration.audio)

	def incident(message: str, instant: datetime) -> None:
		with _connect_as(Role.PLAYBACK) as connection:
			record(connection, "incident", "stream failed", message, instant)

	shared = Shared(
		lambda: audio, "Radio de test", incident, lambda: datetime.now().astimezone(), lambda: context.retry
	)
	context.station = Station(
		lambda: machincast_streaming.read_usable(lambda: _connect_as(Role.PLAYBACK), KEY),
		shared,
		lambda: context.reload,
	)
	context.station.start({"instant": datetime.now().astimezone()})


@when("la diffusion s'arrête")
def broadcast_stops(context: Context) -> None:
	assert context.station is not None
	context.station.stop()


@when(parsers.parse("un sonore commence, au texte public « {text} »"))
def sound_starts(context: Context, text: str) -> None:
	assert context.station is not None
	context.station.sound_start({"public_text": text})


@when("le relais accepte de nouveau les sources")
def accepting(context: Context) -> None:
	_relay(context).refusal = None


@when(parsers.parse("la destination « {name} » passe au point « {mount} »"))
def new_mount(empty_database: Connection, context: Context, name: str, mount: str) -> None:
	for destination in read_destinations(empty_database, KEY):
		if destination.name == name:
			moved = Destination(
				destination.name,
				f"http://127.0.0.1:{_relay(context).port}{mount}",
				destination.user,
				"",
				destination.format,
				destination.mode,
				destination.bitrate,
				destination.active,
				destination.stream_name,
			)
			_write(empty_database, moved)


@when("la fenêtre de la diffusion en stream s'ouvre")
def open_window(empty_database: Connection, context: Context, qtbot: QtBot) -> None:
	if context.window is not None:
		context.window.close()
	context.window = StreamingWindow(_interface, KEY)
	qtbot.addWidget(context.window)
	context.window.show()


def _window(context: Context) -> StreamingWindow:
	assert context.window is not None
	return context.window


@when(
	parsers.re(
		r"j'y ajoute la destination « (?P<name>[^»]+) », vers « (?P<address>[^»]+) », compte « (?P<user>[^»]+) »,"
		r" mot de passe « (?P<password>[^»]+) », (?P<format_>MP3|Ogg Vorbis|AAC), (?P<mode>CBR|VBR),"
		r" (?P<bitrate>\d+) kb/s$"
	)
)
def add_destination(
	context: Context, name: str, address: str, user: str, password: str, format_: str, mode: str, bitrate: str
) -> None:
	window = _window(context)
	line = window.add()
	window.table.item(line, NAME_COLUMN).setText(name)
	window.table.item(line, ADDRESS_COLUMN).setText(address)
	window.table.item(line, ACCOUNT_COLUMN).setText(user)
	row = window.rows[line]
	row.password.setText(password)
	row.format.setCurrentIndex(row.format.findData(FORMATS[format_]))
	row.mode.setCurrentIndex(row.mode.findData(mode.lower()))
	row.bitrate.setValue(int(bitrate))


@when("j'enregistre la fenêtre")
def save_window(context: Context) -> None:
	_window(context).save()


@when("le plugin de diffusion en stream répond aux sorties de l'antenne")
def outputs(empty_database: Connection, context: Context) -> None:
	context.lines = machincast_streaming.on_air_outputs(_interface)


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.re(r"il s'abonne seulement à ?(?P<points>.*)$"))
def subscribed(context: Context, points: str) -> None:
	assert context.points == re.findall(r"« ([^»]*) »", points)


@then(
	parsers.parse(
		"le relais reçoit sur « {mount} » un flux « {content_type} », au compte « {user} », mot de passe « {password} »"
	)
)
def receives(context: Context, mount: str, content_type: str, user: str, password: str) -> None:
	relay = _relay(context)

	def flowing() -> bool:
		for source in relay.open_sources(mount):
			if len(source.data) > 0:
				return True
		return False

	assert _soon(flowing), f"rien sur {mount}"
	source = relay.open_sources(mount)[-1]
	assert (source.content_type, source.credentials) == (content_type, (user, password))


@then(parsers.re(r"le flux reçu commence par (?P<start>une trame MP3|un en-tête Ogg Vorbis|une trame AAC ADTS)$"))
def stream_start(context: Context, start: str) -> None:
	relay = _relay(context)
	source = relay.sources[-1]
	assert _soon(lambda: len(source.data) >= 64)
	data = bytes(source.data)
	if start == "une trame MP3":
		# Synchronisation, MPEG-1, couche III.
		assert (data[0], data[1] & 0xFE) == (0xFF, 0xFA), data[:4]
	if start == "une trame AAC ADTS":
		assert (data[0], data[1] & 0xF6) == (0xFF, 0xF0), data[:4]
	if start == "un en-tête Ogg Vorbis":
		assert data.startswith(b"OggS")
		assert b"\x01vorbis" in data[:64]


@then("le relais n'a plus de source")
def no_source(context: Context) -> None:
	relay = _relay(context)

	def closed() -> bool:
		with relay.lock:
			for source in relay.sources:
				if source.open:
					return False
		return True

	assert _soon(closed)


@then(parsers.parse("le relais n'a plus de source sur « {mount} »"))
def no_source_on(context: Context, mount: str) -> None:
	assert _soon(lambda: _relay(context).open_sources(mount) == [])


@then(parsers.parse("le relais ne reçoit rien sur « {mount} »"))
def nothing(context: Context, mount: str) -> None:
	time.sleep(1.5)
	assert _relay(context).received(mount) == b""
	assert _relay(context).open_sources(mount) == []


@then(
	parsers.parse(
		"le relais reçoit pour « {mount} » le titre « {song} », au compte « {user} », mot de passe « {password} »"
	)
)
def title_received(context: Context, mount: str, song: str, user: str, password: str) -> None:
	relay = _relay(context)

	def titled() -> bool:
		with relay.lock:
			for title in relay.titles:
				if (title.mount, title.song, title.credentials) == (mount, song, (user, password)):
					return True
		return False

	assert _soon(titled), relay.titles


@then(parsers.parse("le flux reçu sur « {mount} » a bientôt un nouveau flux Ogg Vorbis au titre « {song} »"))
def chained(context: Context, mount: str, song: str) -> None:
	relay = _relay(context)
	marker = b"TITLE=" + song.encode()

	def found() -> bool:
		data = relay.received(mount)
		return (marker in data) and (data.count(b"\x01vorbis") >= 2)

	assert _soon(found)


@then("le relais n'a reçu aucune demande d'administration")
def no_admin(context: Context) -> None:
	assert _relay(context).titles == []


def _incidents(connection: Connection, kind: str) -> list[str]:
	found = []
	for (message,) in connection.execute(
		"SELECT message FROM log WHERE level = 'incident' AND kind = %s ORDER BY id", (kind,)
	).fetchall():
		found.append(str(message))
	return found


@then(parsers.re(r"le log a bientôt l'incident « (?P<kind>[^»]+) » : « (?P<message>.+) »$"))
def incident(empty_database: Connection, kind: str, message: str) -> None:
	assert _soon(lambda: message in _incidents(empty_database, kind)), _incidents(empty_database, kind)


@then(parsers.parse("le log n'a qu'un incident « {kind} »"))
def single_incident(empty_database: Connection, kind: str) -> None:
	assert len(_incidents(empty_database, kind)) == 1, _incidents(empty_database, kind)


@then(parsers.parse("la destination « {name} » est en base : {public}"))
def stored(empty_database: Connection, name: str, public: str) -> None:
	found = empty_database.execute(
		"SELECT public FROM parameters WHERE scope = %s AND name = %s", (SCOPE, name)
	).fetchone()
	assert found is not None
	assert found[0] == json.loads(public)


@then("son mot de passe est chiffré en base")
def encrypted(empty_database: Connection, context: Context) -> None:
	found = empty_database.execute("SELECT secret FROM parameters WHERE scope = %s", (SCOPE,)).fetchone()
	assert (found is not None) and (found[0] is not None)
	assert b"hackme" not in bytes(found[0])
	assert read_destinations(empty_database, KEY)[0].password == "hackme"


@then(parsers.parse("elle montre la destination « {name} », vers « {address} », sans montrer son mot de passe"))
def shown(context: Context, name: str, address: str) -> None:
	window = _window(context)
	assert window.table.item(0, NAME_COLUMN).text() == name
	assert window.table.item(0, ADDRESS_COLUMN).text() == address
	assert window.rows[0].password.text() == ""
	assert window.rows[0].password.placeholderText() == "inchangé"
	assert window.table.alternatingRowColors()


@then(parsers.parse("la fenêtre refuse : « {reason} »"))
def refused(context: Context, reason: str) -> None:
	assert _window(context).message.text() == reason


@then(parsers.parse("il répond la ligne « {caption} » : « {text} »"))
def answered(context: Context, caption: str, text: str) -> None:
	shown = []
	for line in context.lines:
		shown.append((line.caption, line.text))
	assert shown == [(caption, text)]
