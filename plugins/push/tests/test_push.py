"""Scénarios du plugin « push » (https://github.com/dascritch/machincast/issues/123).

Les canaux sont des paramètres de la base de test, écrits au rôle de l'interface ; les envois partent vers un serveur
HTTP local (tests/receiver.py). Le Pusher de Machin player est appelé directement, sans attendre son délai, avec une
horloge fixe ; ses incidents s'écrivent au log, au rôle de la lecture. La fenêtre du plugin s'ouvre seule.
"""

import base64
import dataclasses
import re
import shutil
import socket
import subprocess
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import psycopg
import pytest
from machincast_push import antenna, channels, implant, rendering, sending
from machincast_push.antenna import Antenna, Item
from machincast_push.channels import Channel
from machincast_push.pushing import FAILED, Incidents, Pusher, incident_message
from machincast_push.window import PushWindow
from PySide6.QtWidgets import QComboBox, QLabel, QLineEdit, QPushButton, QWidget
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot
from receiver import Receiver
from tests.database_fixtures import configuration_test, sample_database_parameters

from conftest import PLUGIN
from machincast.clock import FixedClock
from machincast.configuration import Configuration, Metadata, Parameters, Player
from machincast.database import Role, open_connection
from machincast.player.saving import record
from machincast.shared import parameters

scenarios(str(PLUGIN / "tests" / "features" / "push.feature"))

Owner = psycopg.Connection[tuple[object, ...]]
PARIS = ZoneInfo("Europe/Paris")
NOW = datetime(2026, 12, 1, 8, tzinfo=PARIS)
METADATA = Metadata(hide=False, public_text="Radio de test")
PATIENCE = 10.0
"""L'attente la plus longue d'un envoi, en secondes."""


@dataclass
class Context:
	key: str | None = None
	antenna: Antenna = field(default_factory=lambda: Antenna(now=NOW))
	document: str | None = None
	error: rendering.RenderingError | None = None
	channel: Channel | None = None
	clock: FixedClock = field(default_factory=lambda: FixedClock(NOW))
	pusher: Pusher | None = None
	window: PushWindow | None = None
	events: dict[str, int] = field(default_factory=dict)
	sounds: dict[str, int] = field(default_factory=dict)
	state: dict[str, Any] | None = None
	read: Antenna | None = None
	outcome: sending.Outcome | None = None
	directory: Path | None = None
	implanted: implant.Implant | None = None


@pytest.fixture
def context() -> Iterator[Context]:
	found = Context()
	yield found
	if found.pusher is not None:
		found.pusher.close()


@pytest.fixture
def receiver(monkeypatch: pytest.MonkeyPatch) -> Iterator[Receiver]:
	"""Le serveur local, joint sans le mandataire du poste."""
	monkeypatch.setenv("no_proxy", "127.0.0.1,localhost")
	monkeypatch.setenv("NO_PROXY", "127.0.0.1,localhost")
	found = Receiver()
	yield found
	found.shut_down()


def _player() -> psycopg.Connection[Any]:
	return open_connection(*sample_database_parameters(), Role.PLAYBACK)


def _interface() -> psycopg.Connection[Any]:
	return open_connection(*sample_database_parameters(), Role.INTERFACE)


def _write_incident(channel: str, reason: str, instant: datetime) -> None:
	with _player() as connection:
		record(connection, "incident", FAILED, incident_message(channel, reason), instant)


def pusher(context: Context) -> Pusher:
	if context.pusher is None:
		context.pusher = Pusher(
			connect=_player,
			antenna=lambda _connection: context.antenna,
			key=context.key,
			clock=context.clock,
			incidents=Incidents(_write_incident),
			settle=0.0,
		)
	return context.pusher


def eventually(condition: Callable[[], bool], what: str) -> None:
	"""Attend la condition, en sondant, PATIENCE secondes au plus."""
	limit = time.monotonic() + PATIENCE
	while not condition():
		assert time.monotonic() < limit, what
		time.sleep(0.02)


def _moment(text: str) -> datetime | None:
	if text == "":
		return None
	return datetime.fromisoformat(text).replace(tzinfo=PARIS)


def _hour(text: str) -> datetime:
	hours, minutes = text.split(":")
	return NOW.replace(hour=int(hours), minute=int(minutes))


# ─── Contexte ──────────────────────────────────────────────


@given("une base de test vide")
def database(empty_database: Owner) -> None:
	return


@given(parsers.parse("la clé des secrets « {key} »"))
def secret_key(context: Context, key: str) -> None:
	context.key = key


@given("aucune clé des secrets")
def no_secret_key(context: Context) -> None:
	context.key = None


@given("un serveur HTTP qui reçoit les envois")
def server(receiver: Receiver) -> None:
	return


# ─── Templates ─────────────────────────────────────────────


@given("l'antenne :")
def on_air(context: Context, datatable: list[list[str]]) -> None:
	events: dict[int, Item] = {}
	titles: dict[int, Item] = {}
	for what, rank, name, start, end in datatable[1:]:
		item = Item(name.strip(), start=_moment(start.strip()), end=_moment(end.strip()))
		if what.strip() == "event":
			events[int(rank)] = item
		else:
			titles[int(rank)] = item
	context.antenna = Antenna(now=NOW, events=events, titles=titles)


@when("le template est rendu :")
def rendered(context: Context, docstring: str) -> None:
	try:
		context.document = rendering.render(docstring, context.antenna)
	except rendering.RenderingError as error:
		context.error = error


@then("le document est :")
def document_is(context: Context, docstring: str) -> None:
	assert context.error is None, context.error
	assert context.document == docstring


@then(parsers.parse("le rendu échoue à la ligne {line:d}, en disant « {reason} »"))
def rendering_fails(context: Context, line: int, reason: str) -> None:
	assert context.error is not None, context.document
	assert context.error.line == line, context.error
	assert reason in context.error.reason, context.error


# ─── Envoi ─────────────────────────────────────────────────


def _channel(context: Context, receiver: Receiver, name: str) -> Channel:
	if (context.channel is None) or (context.channel.name != name):
		context.channel = Channel(name=name, url=receiver.address(name), delay=0.0)
	return context.channel


@given(parsers.parse("le canal « {name} » :"))
def channel_settings(context: Context, receiver: Receiver, name: str, datatable: list[list[str]]) -> None:
	settings: dict[str, Any] = {}
	for key, value in datatable[1:]:
		settings[key] = value
	settings["headers"] = tuple(settings.get("headers", "").split(","))
	context.channel = dataclasses.replace(_channel(context, receiver, name), **settings)


@given(parsers.parse("les secrets du canal « {name} » :"))
def channel_secrets(context: Context, receiver: Receiver, name: str, datatable: list[list[str]]) -> None:
	secrets: dict[str, Any] = {channels.SECRET_HEADERS: {}}
	for key, value in datatable[1:]:
		if key in (channels.PASSWORD, channels.TOKEN):
			secrets[key] = value
		else:
			secrets[channels.SECRET_HEADERS][key] = value
	context.channel = dataclasses.replace(_channel(context, receiver, name), secrets=secrets)


@given(parsers.parse("le canal « {name} », {count:d} tentatives, à {delay:d} seconde l'une de l'autre"))
def channel_attempts(context: Context, receiver: Receiver, name: str, count: int, delay: int) -> None:
	context.channel = dataclasses.replace(_channel(context, receiver, name), attempts=count, delay=float(delay))


@given("le serveur répond 503 à toutes les demandes")
def always_failing(receiver: Receiver) -> None:
	receiver.failures = -1


@given("le serveur répond 503 à la première demande")
def first_failing(receiver: Receiver) -> None:
	receiver.failures = 1


@when(parsers.re(r"le canal « (?P<name>[^»]+) » envoie « (?P<document>[^»]+) »(?: à (?P<hour>\d\d:\d\d))?$"))
def sends(context: Context, receiver: Receiver, name: str, document: str, hour: str | None) -> None:
	if hour is not None:
		context.clock = FixedClock(_hour(hour))
		if context.pusher is not None:
			context.pusher.clock = context.clock
	context.outcome = pusher(context).deliver(_channel(context, receiver, name), document)


@then(
	parsers.parse(
		"le serveur a reçu un {method}, de type « {content_type} », en {encoding}, avec l'en-tête « {header} » valant"
		" « {value} »"
	)
)
def received_one(receiver: Receiver, method: str, content_type: str, encoding: str, header: str, value: str) -> None:
	(found,) = receiver.all()
	assert (found.method, found.headers["Content-Type"], found.body, found.headers[header]) == (
		method,
		content_type,
		"<titre>Café</titre>".encode(encoding),
		value,
	)
	if (header == "Authorization") and (value.startswith("Basic ")):
		assert base64.b64decode(value.removeprefix("Basic ")) == b"radio:secret"


@then(parsers.parse("le serveur a reçu {count:d} demandes"))
def received_count(receiver: Receiver, count: int) -> None:
	eventually(lambda: len(receiver.all()) >= count, f"{count} demandes : {receiver.all()}")
	assert len(receiver.all()) == count, receiver.all()


def _incidents(empty_database: Owner) -> list[tuple[object, ...]]:
	return empty_database.execute("SELECT kind, message FROM log WHERE level = 'incident' ORDER BY id").fetchall()


@then(parsers.re(r"le log a (?P<count>\d+) incidents? « (?P<kind>[^»]+) » : « (?P<message>[^»]+) »"))
def logged(empty_database: Owner, count: str, kind: str, message: str) -> None:
	expected = []
	for _index in range(int(count)):
		expected.append((kind, message))
	assert _incidents(empty_database) == expected


@then("le log n'a aucun incident")
def nothing_logged(empty_database: Owner) -> None:
	assert _incidents(empty_database) == []


# ─── Machin player ─────────────────────────────────────────


def _save_channel(context: Context, receiver: Receiver, name: str, template: str, *, enabled: bool) -> None:
	channel = Channel(name=name, url=receiver.address(name), template=template, enabled=enabled, delay=0.0)
	with _interface() as connection, connection.transaction():
		parameters.write(connection, (channels.SCOPE, name), channels.public_part(channel), {}, context.key)


@given(parsers.re(r"le canal « (?P<name>[^»]+) », au template « (?P<template>.+) »$"))
def channel_template(context: Context, receiver: Receiver, name: str, template: str) -> None:
	_save_channel(context, receiver, name, template, enabled=True)


@given(parsers.re(r"le canal « (?P<name>[^»]+) », désactivé, au template « (?P<template>.+) »$"))
def disabled_channel(context: Context, receiver: Receiver, name: str, template: str) -> None:
	_save_channel(context, receiver, name, template, enabled=False)


@when("Machin player annonce un nouveau titre")
@when("Machin player annonce un nouvel événement")
def announced(context: Context) -> None:
	pusher(context).push()


def _from(receiver: Receiver, name: str) -> list[str]:
	found = []
	for request in receiver.all():
		if request.path == f"/{name}":
			found.append(request.body.decode())
	return found


@then(parsers.parse("le serveur a reçu, du canal « {name} », « {document} »"))
def received_from(receiver: Receiver, name: str, document: str) -> None:
	eventually(lambda: document in _from(receiver, name), f"{name} : {_from(receiver, name)}")


@then(parsers.parse("le serveur n'a rien reçu du canal « {name} »"))
def nothing_from(receiver: Receiver, name: str) -> None:
	assert _from(receiver, name) == []


@given(
	parsers.re(
		r"l'émission « (?P<name>[^»]+) », au nom public « (?P<public>[^»]+) »(?P<hides>, qui masque ses sonores)?,"
		r" de (?P<start>\d\d:\d\d) à (?P<end>\d\d:\d\d)$"
	)
)
def show(
	context: Context, empty_database: Owner, name: str, public: str, hides: str | None, start: str, end: str
) -> None:
	row = empty_database.execute(
		"INSERT INTO events (internal_name, public_name, priority, starts_at, ends_at, hide_metadata)"
		" VALUES (%s, %s, 'show', %s, %s, %s) RETURNING id",
		(name, public, _hour(start), _hour(end), hides is not None),
	).fetchone()
	assert row is not None
	context.events[name] = int(str(row[0]))


def _sound(context: Context, empty_database: Owner, name: str) -> tuple[int, str, str]:
	artist, title = name.split(" – ")
	if name not in context.sounds:
		row = empty_database.execute(
			"INSERT INTO sounds (type, location, artist, title) VALUES ('file', %s, %s, %s) RETURNING id",
			(f"/srv/{title}.flac", artist, title),
		).fetchone()
		assert row is not None
		context.sounds[name] = int(str(row[0]))
	return context.sounds[name], artist, title


@given(parsers.re(r"le passage (?P<how>terminé|en cours) de « (?P<name>[^»]+) » dans « (?P<event>[^»]+) »$"))
def play(context: Context, empty_database: Owner, how: str, name: str, event: str) -> None:
	sound, artist, title = _sound(context, empty_database, name)
	count = empty_database.execute("SELECT count(*) FROM airplay").fetchone()
	assert count is not None
	start = NOW.replace(minute=int(str(count[0])))
	empty_database.execute(
		"INSERT INTO airplay (play_id, started_at, sound_id, event_id, artist, title, location)"
		" VALUES (gen_random_uuid(), %s, %s, %s, %s, %s, %s)",
		(start, sound, context.events[event], artist, title, f"/srv/{title}.flac"),
	)
	if how == "terminé":
		empty_database.execute(
			"UPDATE airplay SET ended_at = started_at + interval '1 minute', played_duration = interval '1 minute',"
			" without_incident = true WHERE ended_at IS NULL"
		)


@given(
	parsers.parse(
		"l'état publié : en cours « {current} » dans « {event} », puis « {following} » dans « {following_event} »,"
		" événement suivant « {next_event} »"
	)
)
def published(
	context: Context,
	empty_database: Owner,
	current: str,
	event: str,
	following: str,
	following_event: str,
	next_event: str,
) -> None:
	sound, artist, title = _sound(context, empty_database, current)
	coming, coming_artist, coming_title = _sound(context, empty_database, following)
	context.state = {
		"current": {
			"sound_id": sound,
			"artist": artist,
			"title": title,
			"event_id": context.events[event],
			"event_start": "2026-12-01T07:00:00",
			"event_end": "2026-12-01T09:00:00",
		},
		"next": {
			"sound_id": coming,
			"artist": coming_artist,
			"title": coming_title,
			"event_id": context.events[following_event],
			"duration": 180.0,
		},
		"next_event": {"id": context.events[next_event], "start": "2026-12-01T09:00:00", "end": "2026-12-01T09:15:00"},
		"upcoming": [],
	}


@when("l'antenne est lue par Machin player")
def read_by_player(context: Context) -> None:
	with _player() as connection:
		context.read = antenna.build(connection, context.state, METADATA, NOW)


@then("l'antenne est :")
def antenna_is(context: Context, datatable: list[list[str]]) -> None:
	assert context.read is not None
	found = [datatable[0]]
	for what, items in (("event", context.read.events), ("title", context.read.titles)):
		for rank in sorted(items, reverse=True):
			if items[rank].name is not None:
				found.append([what, str(rank), str(items[rank].name)])
	assert found == datatable


# ─── Fenêtre du plugin ─────────────────────────────────────


@pytest.fixture
def parent(qtbot: QtBot) -> Iterator[QWidget]:
	widget = QWidget()
	qtbot.addWidget(widget)
	yield widget


def _configuration(context: Context, tmp_path: Path) -> Configuration:
	sample = configuration_test()
	return dataclasses.replace(
		sample,
		parameters=Parameters(key=context.key),
		player=Player(state_socket=tmp_path / "absente.sock", intranet_socket=tmp_path / "absente-intranet.sock"),
		metadata=METADATA,
	)


def window(context: Context) -> PushWindow:
	assert context.window is not None
	return context.window


@when("la fenêtre du plugin s'ouvre")
def opens(context: Context, parent: QWidget, tmp_path: Path) -> None:
	context.window = PushWindow(_configuration(context, tmp_path), _interface, parent, FixedClock(NOW))


@when(parsers.parse("je crée le canal « {name} »"))
def creates(context: Context, name: str) -> None:
	window(context).create_channel(name)


@when(parsers.parse("je choisis le canal « {name} »"))
def chooses(context: Context, name: str) -> None:
	window(context).choose(name)


def _field(context: Context, label: str) -> QWidget:
	form = window(context).form
	for row in range(form.rowCount()):
		item = form.itemAt(row, form.ItemRole.LabelRole)
		if (item is not None) and (isinstance(item.widget(), QLabel)):
			shown = item.widget()
			assert isinstance(shown, QLabel)
			if shown.text() == label:
				field_item = form.itemAt(row, form.ItemRole.FieldRole)
				assert field_item is not None
				return field_item.widget()
	raise AssertionError(label)


@when("je règle le canal :")
def sets(context: Context, datatable: list[list[str]]) -> None:
	for label, value in datatable[1:]:
		found = _field(context, label)
		if isinstance(found, QComboBox):
			index = found.findText(value)
			assert index >= 0, value
			found.setCurrentIndex(index)
		else:
			assert isinstance(found, QLineEdit)
			found.setText(value)


@when("j'enregistre le canal")
def saves(context: Context) -> None:
	window(context).save()


@then(
	parsers.parse("le canal « {name} » est en base, à l'adresse « {url} », avec le secret « {secret} » = « {value} »")
)
def saved(context: Context, name: str, url: str, secret: str, value: str) -> None:
	with _player() as connection, connection.transaction():
		found = parameters.read(connection, channels.SCOPE, name, context.key)
	assert found is not None
	assert (found.public["url"], found.secret) == (url, {secret: value})


@then(parsers.parse("le champ « {label} » est vide, et dit « {text} »"))
def empty_field(context: Context, label: str, text: str) -> None:
	found = _field(context, label)
	assert isinstance(found, QLineEdit)
	assert (found.text(), found.placeholderText()) == ("", text)


@when(parsers.parse("je règle le template du canal : « {template} »"))
def sets_template(context: Context, template: str) -> None:
	window(context).template.setPlainText(template)


@when(parsers.parse("je règle l'adresse du canal sur le serveur HTTP"))
def sets_address(context: Context, receiver: Receiver) -> None:
	window(context).url.setText(receiver.address("rds_fm"))


@when(parsers.parse("je clique sur « {text} »"))
def clicks(context: Context, text: str) -> None:
	for button in window(context).findChildren(QPushButton):
		if button.text() == text:
			button.click()
			return
	raise AssertionError(text)


@then(parsers.parse("l'aperçu montre « {text} »"))
def preview_shows(context: Context, text: str) -> None:
	assert window(context).preview.toPlainText() == text


@then(parsers.parse("l'aperçu dit « {text} »"))
def preview_says(context: Context, text: str) -> None:
	assert text in window(context).preview.toPlainText()


@then(parsers.parse("le résultat dit bientôt « {text} »"))
def result_soon(context: Context, qtbot: QtBot, text: str) -> None:
	qtbot.waitUntil(lambda: window(context).result.text() == text, timeout=int(PATIENCE * 1000))


@then(parsers.parse("le résultat dit « {text} »"))
def result_says(context: Context, text: str) -> None:
	assert text in window(context).result.text()


@then(parsers.parse("le serveur a reçu « {document} »"))
def received_document(receiver: Receiver, document: str) -> None:
	bodies = []
	for request in receiver.all():
		bodies.append(request.body.decode())
	assert document in bodies, bodies


@then(parsers.parse("la portée « {scope} » n'a aucun canal"))
def no_channel(scope: str) -> None:
	with _player() as connection, connection.transaction():
		assert parameters.read_scope(connection, scope, None) == []


# ─── Implant PHP (https://github.com/dascritch/machincast/issues/665) ───

WORDS = re.compile(r"^implant_machincast_\w{4}\.php$", re.ASCII)
TOKEN = re.compile(r"^\w{8}$", re.ASCII)


def _free_port() -> int:
	with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
		probe.bind(("127.0.0.1", 0))
		return int(probe.getsockname()[1])


@pytest.fixture
def php_servers() -> Iterator[list[subprocess.Popen[bytes]]]:
	"""Les serveurs PHP intégrés des scénarios, arrêtés à leur fin."""
	if shutil.which("php") is None:
		pytest.skip("php manquant : apt install php-cli")
	servers: list[subprocess.Popen[bytes]] = []
	yield servers
	for server in servers:
		server.terminate()
		server.wait(timeout=10)


def _serve(php_servers: list[subprocess.Popen[bytes]], directory: Path) -> str:
	port = _free_port()
	server = subprocess.Popen(
		["php", "-S", f"127.0.0.1:{port}", "-t", str(directory)],
		stdout=subprocess.DEVNULL,
		stderr=subprocess.DEVNULL,
	)
	php_servers.append(server)

	def listening() -> bool:
		with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
			return probe.connect_ex(("127.0.0.1", port)) == 0

	eventually(listening, "le serveur PHP n'écoute pas")
	return f"http://127.0.0.1:{port}"


@when("je génère l'implant PHP du canal dans un répertoire")
def generates(context: Context, tmp_path: Path) -> None:
	context.directory = tmp_path / "site"
	context.directory.mkdir()
	assert window(context).generate_implant(context.directory) is not None, window(context).result.text()


def _script(context: Context) -> Path:
	assert context.directory is not None
	(found,) = list(context.directory.iterdir())
	return found


@then("le répertoire a un script « implant_machincast_XXXX.php », XXXX de 4 caractères \\w")
def script_named(context: Context) -> None:
	assert WORDS.match(_script(context).name), _script(context).name


def _stored(context: Context, name: str) -> parameters.Parameter:
	with _player() as connection, connection.transaction():
		found = parameters.read(connection, channels.SCOPE, name, context.key)
	assert found is not None
	return found


@then(
	parsers.parse(
		"le canal « {name} » est en base, envoyé par l'implant PHP, au fichier « {filename} », avec sa clé publique et"
		" le nom du script"
	)
)
def implant_saved(context: Context, name: str, filename: str) -> None:
	public = _stored(context, name).public
	assert (public["transport"], public["filename"], public["implant"]) == (
		channels.IMPLANT,
		filename,
		_script(context).name,
	)
	assert len(base64.b64decode(public["public_key"])) == 32


@then(
	parsers.parse(
		"le canal « {name} » a, chiffrés, une clé privée et un jeton de 8 caractères \\w, que le script ne contient pas"
	)
)
def implant_secrets(context: Context, name: str) -> None:
	secret = _stored(context, name).secret
	text = _script(context).read_text(encoding="utf-8")
	assert len(base64.b64decode(secret[channels.PRIVATE_KEY])) == 32
	assert TOKEN.match(secret[channels.IMPLANT_TOKEN])
	assert secret[channels.PRIVATE_KEY] not in text


@then("le script embarque la clé publique du canal et son jeton")
def script_keys(context: Context) -> None:
	stored = _stored(context, "site")
	text = _script(context).read_text(encoding="utf-8")
	assert f"'{stored.public['public_key']}'" in text
	assert f"'{stored.secret[channels.IMPLANT_TOKEN]}'" in text


@given(parsers.parse("le canal « {name} » envoyé par un implant PHP, servi par PHP, au fichier « {filename} »"))
def served_implant(
	context: Context, php_servers: list[subprocess.Popen[bytes]], tmp_path: Path, name: str, filename: str
) -> None:
	context.implanted = implant.new_implant()
	context.directory = tmp_path / "site"
	context.directory.mkdir()
	(context.directory / context.implanted.name).write_text(implant.script(context.implanted), encoding="utf-8")
	address = _serve(php_servers, context.directory)
	context.channel = Channel(
		name=name,
		transport=channels.IMPLANT,
		url=f"{address}/{context.implanted.name}",
		filename=filename,
		attempts=1,
		delay=0.0,
		secrets={channels.PRIVATE_KEY: context.implanted.private_key, channels.IMPLANT_TOKEN: context.implanted.token},
	)


@then(parsers.parse("l'implant a répondu « {reason} »"))
def implant_answered(context: Context, reason: str) -> None:
	assert context.outcome is not None
	assert context.outcome.reason == reason, context.outcome


@then(parsers.parse("le répertoire de l'implant contient « {filename} » : « {content} »"))
def deposited(context: Context, filename: str, content: str) -> None:
	assert context.directory is not None
	assert (context.directory / filename).read_text(encoding="utf-8") == content


def _crafted(context: Context, deviation: str) -> sending.Outcome:
	"""Un envoi à l'implant, écarté de ce qu'enverrait son canal comme le dit le scénario."""
	assert (context.channel is not None) and (context.implanted is not None)
	token = context.implanted.token
	private_key = context.implanted.private_key
	instant = int(time.time())
	files = {"onair.xml": b"<onair/>"}
	query = f"?{token}"
	found = re.match(r"au fichier « (.+) »$", deviation)
	if found is not None:
		files = {found.group(1): b"<onair/>"}
	match deviation:
		case "sans jeton":
			query = ""
		case "avec un autre jeton":
			query = "?AAAAAAAA"
		case "avec un second argument":
			query = f"?{token}&a=1"
		case "signé d'une autre clé":
			private_key = implant.new_implant().private_key
		case "signé il y a 10 minutes":
			instant -= 600
		case "sans fichier":
			files = {}
	body = implant.payload(files)
	headers = implant.signed_headers(private_key, instant, body)
	method = "POST"
	if deviation == "en GET":
		method = "GET"
		body = b""
	return sending.post(f"{context.channel.url}{query}", body, headers, method)


@when(parsers.parse("l'implant reçoit un envoi {deviation}"))
def implant_receives(context: Context, deviation: str) -> None:
	context.outcome = _crafted(context, deviation)


@then(parsers.parse("l'implant répond {code:d}"))
def implant_code(context: Context, code: int) -> None:
	assert context.outcome is not None
	assert context.outcome.status == code, context.outcome


@then("le répertoire de l'implant ne contient que son script")
def only_script(context: Context) -> None:
	assert (context.directory is not None) and (context.implanted is not None)
	names = []
	for path in context.directory.iterdir():
		names.append(path.name)
	assert names == [context.implanted.name]
