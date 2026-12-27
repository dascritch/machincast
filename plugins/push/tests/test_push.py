"""Scénarios du plugin « push » (https://github.com/dascritch/machincast/issues/123), et de ses règles
(https://github.com/dascritch/machincast/issues/916).

Ceux des règles (push_rules.feature) se jouent sur une grille, un airplay et des réglages en mémoire, sans PostgreSQL ; pour
les autres, ils sont dans la base de test, que le plugin ouvre au rôle du binaire. Les envois partent vers un serveur HTTP
local (tests/receiver.py). Le Pusher de Machin cast est appelé directement, sans attendre son délai, avec une horloge
fixe. La fenêtre du plugin s'ouvre seule.
"""

import base64
import dataclasses
import hashlib
import json
import re
import shutil
import socket
import subprocess
import threading
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import machincast_push
import psycopg
import pytest
from machincast_push import antenna, charsets, implant, model, rendering, sending
from machincast_push.antenna import Antenna, Item, Show
from machincast_push.model import Destination, Document, Publication
from machincast_push.push_postgres import PostgresPush
from machincast_push.push_repository import PushRepository, References
from machincast_push.pushing import FAILED, Incidents, Pusher, incident_message
from machincast_push.rendering import Rendered
from machincast_push.window import PushWindow
from push_doubles import Base, InMemoryPush, Play, Scene
from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
	QCheckBox,
	QComboBox,
	QFormLayout,
	QFrame,
	QLabel,
	QLineEdit,
	QListWidget,
	QPushButton,
	QSpinBox,
	QWidget,
)
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot
from receiver import REDIRECTED, Receiver
from tests.database_fixtures import configuration_test
from tests.modals import click_modal
from tests.published import published as published_state
from tests.waiting import quiet

from conftest import PLUGIN
from machincast import plugins
from machincast.clock import FixedClock
from machincast.configuration import Configuration, Metadata, Parameters, Player
from machincast.interface import dialogs
from machincast.plugins.manifest import read
from machincast.plugins.points import Points
from machincast.plugins.repository import Opener
from machincast.shared import parameters
from machincast.shared.colours import EVENT_COLOUR
from machincast.shared.grid import DAYS, NEVER, SUBSTITUTIONS, Event, Priority, Replay, Substitution
from machincast.shared.metadata import EVENT_METADATA
from machincast.shared.protocol import player_pb2 as contract

scenarios(
	str(PLUGIN / "tests" / "features" / "push.feature"),
	str(PLUGIN / "tests" / "features" / "push_rules.feature"),
)

Owner = psycopg.Connection[tuple[object, ...]]
PARIS = ZoneInfo("Europe/Paris")
NOW = datetime(2026, 12, 1, 8, tzinfo=PARIS)
METADATA = Metadata(hide=False, public_text="Radio de test")
JPEG = bytes.fromhex("ffd8ffe000104a46494600010100000100010000ffd9")
"""Une image JPEG minimale, pour un document lu d'un fichier du poste."""
PATIENCE = 10.0
"""L'attente la plus longue d'un envoi, en secondes."""


@dataclass
class Context:
	memory: InMemoryPush = field(default_factory=InMemoryPush)
	base: Base | None = None
	"""La base de test, pour les scénarios dans MachinCast ; sans elle, le scénario se joue en mémoire."""
	points: Points = field(default_factory=Points)
	"""Les points où s'abonne le plugin, tel que le charge un binaire."""
	key: str | None = None
	antenna: Antenna = field(default_factory=lambda: Antenna(now=NOW))
	document: str | None = None
	error: rendering.RenderingError | None = None
	destination: Destination | None = None
	content_type: str = "application/xml"
	encoding: str = "utf-8"
	images: Path | None = None
	configuration_file: Path | None = None
	local_root: Path | None = None
	clock: FixedClock = field(default_factory=lambda: FixedClock(NOW))
	pusher: Pusher | None = None
	window: PushWindow | None = None
	events: dict[str, int] = field(default_factory=dict)
	sounds: dict[str, int] = field(default_factory=dict)
	played: int = 0
	"""Les passages déjà préparés, un par minute."""
	state: contract.State | None = None
	read: Antenna | None = None
	outcome: sending.Outcome | None = None
	directory: Path | None = None
	implanted: implant.Implant | None = None
	rendered: Rendered | None = None
	rendered_document: Document = field(default_factory=lambda: Document(filename=""))
	finished: threading.Event = field(default_factory=threading.Event)
	question: str = ""

	@property
	def scene(self) -> Scene:
		return (self.base) or (self.memory)

	def name_of(self, event: object) -> str | None:
		"""Le nom interne d'un événement du scénario."""
		return {identifier: name for name, identifier in self.events.items()}.get(int(str(event)))


@pytest.fixture
def context() -> Iterator[Context]:
	found = Context()
	yield found
	if found.pusher is not None:
		found.pusher.close()
	found.points.notify("cast.air_stop")
	found.points.close()


@pytest.fixture
def receiver(monkeypatch: pytest.MonkeyPatch) -> Iterator[Receiver]:
	"""Le serveur local, joint sans le mandataire du poste."""
	monkeypatch.setenv("no_proxy", "127.0.0.1,localhost")
	monkeypatch.setenv("NO_PROXY", "127.0.0.1,localhost")
	found = Receiver()
	yield found
	found.shut_down()


def _plugin(context: Context, executable: str) -> plugins.Plugin:
	"""Le plugin, tel que ce binaire le charge, sur la base de test à la place de celle de production."""
	configuration = configuration_test()
	database = dataclasses.replace(configuration.database, production=configuration.database.test)
	configuration = dataclasses.replace(configuration, database=database, parameters=Parameters(key=context.key))
	binary = plugins.Context("0.9", executable, configuration, {}, {}, plugins.Live())
	return plugins.Plugin(read(PLUGIN), PLUGIN, binary, context.points)


def _opener(context: Context, executable: str) -> Opener[PushRepository]:
	"""De quoi ouvrir le dépôt, au rôle de ce binaire en base."""
	if context.base is None:
		return context.memory.opened
	return _plugin(context, executable).repository(PostgresPush)


def pusher(context: Context) -> Pusher:
	if context.pusher is None:
		open_push = _opener(context, "Machin_cast")

		def write_incident(subject: str, reason: str, instant: datetime) -> None:
			with open_push() as repository:
				repository.note_incident(FAILED, incident_message(subject, reason), instant)

		context.pusher = Pusher(
			open_push=open_push,
			antenna=lambda _repository: context.antenna,
			key=context.key,
			clock=context.clock,
			incidents=Incidents(write_incident),
			grid=lambda repository, days: antenna.grid_shows(repository, context.clock.now(), days),
			weeks=lambda repository, days: antenna.week_shows(repository, context.clock.now(), days),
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


@given("la base de test")
def database(empty_database: Owner, context: Context) -> None:
	context.base = Base(empty_database)


@given("une base injoignable")
@when("la base devient injoignable")
def unreachable(context: Context) -> None:
	context.memory.reachable = False


@when("la base répond de nouveau")
def reachable(context: Context) -> None:
	context.memory.reachable = True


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


def _destination(context: Context, receiver: Receiver, name: str) -> Destination:
	if (context.destination is None) or (context.destination.name != name):
		context.destination = Destination(name=name, url=receiver.address(name), delay=0.0)
	return context.destination


@given(parsers.parse("la destination « {name} » :"))
def destination_settings(context: Context, receiver: Receiver, name: str, datatable: list[list[str]]) -> None:
	settings: dict[str, Any] = {}
	for key, value in datatable[1:]:
		settings[key] = value
	settings["headers"] = tuple(settings.get("headers", "").split(","))
	context.destination = dataclasses.replace(_destination(context, receiver, name), **settings)


@given(parsers.parse("le document de type « {content_type} », en {encoding}"))
def document_settings(context: Context, content_type: str, encoding: str) -> None:
	context.content_type = content_type
	context.encoding = encoding


@given(parsers.parse("les secrets de la destination « {name} » :"))
def destination_secrets(context: Context, receiver: Receiver, name: str, datatable: list[list[str]]) -> None:
	secrets: dict[str, Any] = {model.SECRET_HEADERS: {}}
	for key, value in datatable[1:]:
		if key in (model.PASSWORD, model.TOKEN):
			secrets[key] = value
		else:
			secrets[model.SECRET_HEADERS][key] = value
	context.destination = dataclasses.replace(_destination(context, receiver, name), secrets=secrets)


@given(parsers.parse("la destination « {name} », {count:d} tentatives, à {delay:d} seconde l'une de l'autre"))
def destination_attempts(context: Context, receiver: Receiver, name: str, count: int, delay: int) -> None:
	context.destination = dataclasses.replace(_destination(context, receiver, name), attempts=count, delay=float(delay))


@given("le serveur répond 503 à toutes les demandes")
@when("le serveur répond 503 à toutes les demandes")
def always_failing(receiver: Receiver) -> None:
	receiver.failures = -1


@given(parsers.parse("le serveur redirige toutes les demandes, par un {code:d}"))
@when(parsers.parse("le serveur redirige toutes les demandes, par un {code:d}"))
def redirecting(receiver: Receiver, code: int) -> None:
	receiver.redirection = code


@given("le serveur répond 503 à la première demande")
def first_failing(receiver: Receiver) -> None:
	receiver.failures = 1


@when(parsers.re(r"la destination « (?P<name>[^»]+) » reçoit « (?P<document>[^»]+) »(?: à (?P<hour>\d\d:\d\d))?$"))
def receives(context: Context, receiver: Receiver, name: str, document: str, hour: str | None) -> None:
	"""Le document « onair.xml » de la publication « onair », envoyé à la destination."""
	if hour is not None:
		context.clock = FixedClock(_hour(hour))
		if context.pusher is not None:
			context.pusher.clock = context.clock
	rendered = Rendered("onair.xml", context.content_type, document.encode(context.encoding))
	context.outcome = pusher(context).deliver(_destination(context, receiver, name), "onair", (rendered,))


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


@then(parsers.re(r"le log a (?P<count>\d+) incidents? « (?P<kind>[^»]+) » : « (?P<message>.+) »$"))
def logged(context: Context, count: str, kind: str, message: str) -> None:
	incidents = context.scene.incidents
	eventually(lambda: len(incidents()) >= int(count), f"incidents : {incidents()}")
	assert incidents() == [(kind, message)] * int(count)


@then(parsers.parse("le log a un incident « {kind} » de « {destination} »"))
def logged_of(context: Context, kind: str, destination: str) -> None:
	incidents = context.scene.incidents
	eventually(lambda: incidents() != [], "aucun incident")
	((found_kind, message),) = incidents()
	assert (found_kind, message.startswith(f"“{destination}”: ")) == (kind, True), message


@then(
	parsers.parse("le log a un incident « push failed » : HTTP {code:d}, avec la nouvelle adresse, sans son argument")
)
def logged_redirection(context: Context, receiver: Receiver, code: int) -> None:
	address = receiver.address(REDIRECTED.removeprefix("/"))
	assert context.scene.incidents() == [("push failed", f"“rds_fm”: onair: onair.xml: HTTP {code} → {address}")]


@then("le log n'a aucun incident")
def nothing_logged(context: Context) -> None:
	assert context.scene.incidents() == []


# ─── Machin cast ─────────────────────────────────────────


def _save(context: Context, scope: str, name: str, public: dict[str, Any], secret: dict[str, Any]) -> None:
	context.scene.store(parameters.Parameter(scope, name, public, secret), context.key)


@given(parsers.parse("la destination « {name} », en HTTP, à l'adresse « {path} », de jeton « {token} »"))
def token_destination(context: Context, receiver: Receiver, name: str, path: str, token: str) -> None:
	url = receiver.address(path.removeprefix("/"))
	destination = Destination(name, url=url, authentication=model.BEARER, delay=0.0)
	_save(context, model.DESTINATIONS, name, model.destination_public(destination), {model.TOKEN: token})


@given(parsers.parse("la destination « {name} », en HTTP, injoignable"))
def unreachable_destination(context: Context, name: str) -> None:
	destination = Destination(name, url=f"http://127.0.0.1:{_free_port()}/", attempts=1, delay=0.0)
	_save(context, model.DESTINATIONS, name, model.destination_public(destination), {})


@then(parsers.parse("le serveur a reçu l'en-tête « {header} » valant « {value} »"))
def received_header(receiver: Receiver, header: str, value: str) -> None:
	(found,) = receiver.all()
	assert found.headers[header] == value


@given(parsers.re(r"la destination « (?P<name>[^»]+) », en HTTP, à l'adresse « (?P<path>[^»]+) »$"))
def http_destination(context: Context, receiver: Receiver, name: str, path: str) -> None:
	url = receiver.address(path.removeprefix("/"))
	_save(context, model.DESTINATIONS, name, model.destination_public(Destination(name, url=url, delay=0.0)), {})


def _publication(
	context: Context,
	name: str,
	destinations: str,
	documents: tuple[Document, ...],
	*,
	enabled: bool,
	trigger: str = model.ON_AIR,
	days: int = model.GRID_DAYS,
	reruns: bool = False,
) -> None:
	names = tuple(re.findall(r"« ([^»]+) »", destinations))
	publication = Publication(
		name=name, enabled=enabled, trigger=trigger, destinations=names, documents=documents, days=days, reruns=reruns
	)
	_save(context, model.PUBLICATIONS, name, model.publication_public(publication), {})


@given(
	parsers.re(
		r"la publication « (?P<name>[^»]+) »(?P<disabled>, désactivée)?, vers (?P<destinations>(?:« [^»]+ »(?:, )?)+),"
		r" avec le document « (?P<filename>[^»]+) » : « (?P<template>.+) »$"
	)
)
def one_document(
	context: Context, name: str, disabled: str | None, destinations: str, filename: str, template: str
) -> None:
	_publication(context, name, destinations, (Document(filename, template),), enabled=disabled is None)


@given(
	parsers.re(
		r"la publication « (?P<name>[^»]+) », déclenchée par la grille(?: sur (?P<days>\d+) jours)?"
		r"(?P<reruns>, qui signale les rediffusions)?,"
		r" vers (?P<destinations>(?:« [^»]+ »(?:, )?)+), avec le document « (?P<filename>[^»]+) » : « (?P<template>.+) »$"
	)
)
def grid_document(
	context: Context,
	name: str,
	days: str | None,
	reruns: str | None,
	destinations: str,
	filename: str,
	template: str,
) -> None:
	_publication(
		context,
		name,
		destinations,
		(Document(filename, template),),
		enabled=True,
		trigger=model.GRID,
		days=int((days) or (model.GRID_DAYS)),
		reruns=reruns is not None,
	)


@given(
	parsers.re(
		r"la publication « (?P<name>[^»]+) », vers (?P<destinations>(?:« [^»]+ »(?:, )?)+), avec les documents :$"
	)
)
def documents(context: Context, name: str, destinations: str, datatable: list[list[str]]) -> None:
	found = []
	for filename, template in datatable[1:]:
		found.append(Document(filename, template))
	_publication(context, name, destinations, tuple(found), enabled=True)


@given(parsers.parse("l'image « {name} » du poste"))
def image(context: Context, tmp_path: Path, name: str) -> None:
	context.images = tmp_path / "images"
	context.images.mkdir()
	(context.images / name).write_bytes(JPEG)


@given(
	parsers.re(
		r"la publication « (?P<name>[^»]+) », vers (?P<destinations>(?:« [^»]+ »(?:, )?)+), avec le document"
		r" « (?P<filename>[^»]+) », de type « (?P<content_type>[^»]+) », lu du fichier « (?P<template>.+) »$"
	)
)
def file_document(
	context: Context, name: str, destinations: str, filename: str, content_type: str, template: str
) -> None:
	assert context.images is not None
	path_template = template.replace("{{ images }}", str(context.images))
	document = Document(filename, path_template, source=model.FILE, content_type=content_type)
	_publication(context, name, destinations, (document,), enabled=True)


@when("Machin cast annonce un nouveau titre")
@when("Machin cast annonce un nouvel événement")
def announced(context: Context) -> None:
	pusher(context).push()


@when("un sonore commence")
def sound_starts(context: Context) -> None:
	"""Par le délai du Pusher, comme au point « cast.sound_start »."""
	pusher(context).announce()


@when("l'antenne finit")
def air_ends(context: Context) -> None:
	pusher(context).close()


@when("l'antenne finit, puis reprend")
def air_ends_then_starts(context: Context) -> None:
	pusher(context).close()
	pusher(context).start()


@then("aucun autre envoi ne part")
def nothing_more(receiver: Receiver) -> None:
	count = len(receiver.all())
	quiet(None, 300, reason="un envoi part")
	assert len(receiver.all()) == count


@then(parsers.parse("le journal dit, en une ligne, « {text} »"))
def one_line_error(caplog: pytest.LogCaptureFixture, text: str) -> None:
	"""Une panne ordinaire se dit sans traceback (https://github.com/dascritch/machincast/issues/1076)."""
	(record,) = [found for found in caplog.records if found.levelname == "ERROR"]
	assert record.getMessage().startswith(text), record.getMessage()
	assert record.exc_info is None


@when(parsers.parse("le plugin « push » s'enregistre dans « {executable} »"))
def registers(context: Context, executable: str) -> None:
	machincast_push.register(_plugin(context, executable))


@then(parsers.re(r"il s'abonne seulement à ?(?P<points>.*)$"))
def subscribed(context: Context, points: str) -> None:
	found = {point for point in context.points.declared() if context.points.subscribers(point) != []}
	assert found == set(re.findall(r"« ([^»]+) »", points))


@when("le plugin « push », chargé dans Machin cast, apprend un nouveau titre")
def told_by_cast(context: Context) -> None:
	registers(context, "Machin_cast")
	context.points.notify("cast.sound_start", {})


# ─── Destination modifiée sans redémarrage (https://github.com/dascritch/machincast/issues/788) ───


@given(parsers.parse("la destination « {name} », en HTTP, à l'adresse « {path} », {count:d} tentatives"))
def http_destination_attempts(context: Context, receiver: Receiver, name: str, path: str, count: int) -> None:
	url = receiver.address(path.removeprefix("/"))
	destination = Destination(name, url=url, attempts=count, delay=0.0)
	_save(context, model.DESTINATIONS, name, model.destination_public(destination), {})


@when(parsers.parse("la destination « {name} » passe à l'adresse « {path} »"))
def moved_destination(context: Context, receiver: Receiver, name: str, path: str) -> None:
	http_destination(context, receiver, name, path)


def _titled(name: str) -> Antenna:
	return Antenna(now=NOW, titles={0: Item(name)})


def _while_waiting(context: Context, action: Callable[[], None]) -> None:
	"""L'attente avant la deuxième tentative d'un envoi fait d'abord l'action, une seule fois ; context.finished
	s'arme quand la file de la destination a fini cet envoi."""
	done: list[bool] = []

	def wait(_delay: float) -> bool:
		if done == []:
			done.append(True)
			action()
		return False

	found = pusher(context)
	found.wait = wait
	queued = found.deliver_queued

	def deliver_queued(destination: Destination, publication: str, documents: tuple[Rendered, ...]) -> sending.Outcome:
		try:
			return queued(destination, publication, documents)
		finally:
			context.finished.set()

	found.deliver_queued = deliver_queued  # type: ignore[method-assign]


@given(
	parsers.parse(
		"pendant l'attente d'une deuxième tentative, la destination « {name} » passera à l'adresse « {path} »"
	)
)
def moved_while_waiting(context: Context, receiver: Receiver, name: str, path: str) -> None:
	_while_waiting(context, lambda: http_destination(context, receiver, name, path))


@given(parsers.parse("pendant l'attente d'une deuxième tentative, la destination « {name} » sera supprimée"))
def deleted_while_waiting(context: Context, name: str) -> None:
	def delete() -> None:
		with _opener(context, "Machin_interface")() as repository:
			repository.delete_destination(name)

	_while_waiting(context, delete)


@given("pendant l'attente d'une deuxième tentative, la base deviendra injoignable")
def unreachable_while_waiting(context: Context) -> None:
	_while_waiting(context, lambda: unreachable(context))


@given(
	parsers.parse(
		"pendant l'attente d'une deuxième tentative, Machin cast annoncera les titres « {first} » et « {second} »"
	)
)
def announced_while_waiting(context: Context, first: str, second: str) -> None:
	def announce() -> None:
		for name in (first, second):
			context.antenna = _titled(name)
			pusher(context).push()

	_while_waiting(context, announce)


@then("la file de la destination a fini son envoi")
def finished_sending(context: Context) -> None:
	assert context.finished.wait(PATIENCE)


def _bodies(receiver: Receiver, path: str) -> list[bytes]:
	found = []
	for request in receiver.all():
		if request.path == path:
			found.append(request.body)
	return found


@then(parsers.parse("le serveur a reçu « {path} » : « {content} »"))
def received_at(receiver: Receiver, path: str, content: str) -> None:
	eventually(lambda: content.encode() in _bodies(receiver, path), f"{path} : {_bodies(receiver, path)}")


@then(parsers.parse("le serveur a reçu « {path} », de type « {content_type} », l'image « {name} »"))
def received_image(receiver: Receiver, path: str, content_type: str, name: str) -> None:
	eventually(lambda: JPEG in _bodies(receiver, path), f"{path} : {_bodies(receiver, path)}")
	for request in receiver.all():
		if request.path == path:
			assert request.headers["Content-Type"] == content_type


@given(
	parsers.re(
		r"l'émission « (?P<name>[^»]+) », au nom public « (?P<public>[^»]+) »(?P<hides>, qui masque ses sonores)?,"
		r" de (?P<start>\d\d:\d\d) à (?P<end>\d\d:\d\d)$"
	)
)
def show(context: Context, name: str, public: str, hides: str | None, start: str, end: str) -> None:
	event = Event(0, name, Priority.SHOW, _hour(start), _hour(end), frozenset(), NEVER)
	context.events[name] = context.scene.add_event(event, public, hides=hides is not None)


def _sound(context: Context, name: str) -> tuple[int, str, str]:
	artist, title = name.split(" – ")
	if name not in context.sounds:
		context.sounds[name] = context.scene.add_sound(artist, title)
	return context.sounds[name], artist, title


@given(parsers.re(r"le passage (?P<how>terminé|en cours) de « (?P<name>[^»]+) » dans « (?P<event>[^»]+) »$"))
def play(context: Context, how: str, name: str, event: str) -> None:
	sound, artist, title = _sound(context, name)
	start = NOW.replace(minute=context.played)
	context.played += 1
	references = References(event=context.events[event], sound=sound)
	context.scene.add_play(Play(start, title, artist, references, ended=how == "terminé"))


@given(
	parsers.parse(
		"l'état publié : en cours « {current} » dans « {event} », puis « {following} » dans « {following_event} »,"
		" événement suivant « {next_event} »"
	)
)
def published(
	context: Context,
	current: str,
	event: str,
	following: str,
	following_event: str,
	next_event: str,
) -> None:
	sound, artist, title = _sound(context, current)
	coming, coming_artist, coming_title = _sound(context, following)
	message = {
		"state": "playing",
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
		"next_event": {
			"id": context.events[next_event],
			"name": next_event,
			"priority": "show",
			"start": "2026-12-01T09:00:00",
			"end": "2026-12-01T09:15:00",
		},
		"upcoming": [],
	}
	context.state = published_state(message)


@given(parsers.parse("« {lender} » prête son nom au prochain titre, joué par « {event} »"))
def lent_title(context: Context, lender: str, event: str) -> None:
	assert context.state is not None
	sound = context.state.next.sound
	sound.event.id = context.events[event]
	sound.lender.id = context.events[lender]


@then(parsers.parse("le titre de rang {rank:d} est « {name} », sans artiste ni titre"))
def masked_title(context: Context, rank: int, name: str) -> None:
	assert context.read is not None
	found = context.read.titles[rank]
	assert (found.name, found.artist, found.title) == (name, None, None)


@when("l'antenne est lue par Machin cast")
def read_by_cast(context: Context) -> None:
	with _opener(context, "Machin_cast")() as repository:
		context.read = antenna.build(repository, context.state, METADATA, NOW)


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
	path = sample.path
	if context.configuration_file is not None:
		path = context.configuration_file
	return dataclasses.replace(
		sample,
		path=path,
		parameters=Parameters(key=context.key),
		player=Player(state_socket=tmp_path / "absente.sock", intranet_socket=tmp_path / "absente-intranet.sock"),
		metadata=METADATA,
	)


def window(context: Context) -> PushWindow:
	assert context.window is not None
	return context.window


@when("la fenêtre du plugin s'ouvre")
def opens(context: Context, parent: QWidget, tmp_path: Path) -> None:
	context.window = PushWindow(
		_configuration(context, tmp_path),
		_opener(context, "Machin_interface"),
		parent,
		FixedClock(NOW),
		popups=False,
	)


@when(parsers.re(r"je crée la destination « (?P<name>[^»]+) »$"))
def creates_destination(context: Context, name: str) -> None:
	window(context).destinations.create_destination(name)


@when(parsers.parse("je crée la destination « {name} », à l'adresse du serveur HTTP « {path} »"))
def creates_http_destination(context: Context, receiver: Receiver, name: str, path: str) -> None:
	tab = window(context).destinations
	tab.create_destination(name)
	tab.url.setText(receiver.address(path.removeprefix("/")))
	assert tab.save(), window(context).result.text()


@when(parsers.parse("je choisis la destination « {name} »"))
def chooses_destination(context: Context, name: str) -> None:
	window(context).destinations.choose(name)


def _field(form: QFormLayout, label: str) -> QWidget:
	for row in range(form.rowCount()):
		item = form.itemAt(row, QFormLayout.ItemRole.LabelRole)
		if (item is not None) and (isinstance(item.widget(), QLabel)):
			shown = item.widget()
			assert isinstance(shown, QLabel)
			if shown.text() == label:
				field_item = form.itemAt(row, QFormLayout.ItemRole.FieldRole)
				assert field_item is not None
				return field_item.widget()
	raise AssertionError(label)


@when("je règle la destination :")
def sets_destination(context: Context, datatable: list[list[str]]) -> None:
	for label, value in datatable[1:]:
		found = _field(window(context).destinations.form, label)
		if isinstance(found, QComboBox):
			index = found.findText(value)
			assert index >= 0, value
			found.setCurrentIndex(index)
		else:
			assert isinstance(found, QLineEdit)
			found.setText(value)


@then(parsers.parse("le bouton « Enregistrer » de la destination est {state}"))
def destination_save_state(context: Context, state: str) -> None:
	assert window(context).destinations.save_button.isEnabled() == (state == "disponible")


@then(parsers.parse("le bouton « Enregistrer » de la publication est {state}"))
def publication_save_state(context: Context, state: str) -> None:
	assert window(context).publications.save_button.isEnabled() == (state == "disponible")


@when(parsers.parse("je choisis le document « {filename} » de la publication"))
def chooses_document(context: Context, filename: str) -> None:
	window(context).publications.choose_document(filename)


@when("j'enregistre la destination")
def saves_destination(context: Context) -> None:
	window(context).destinations.save()


def _shown_fields(form: QFormLayout, start: str, end: str) -> str:
	"""Les champs montrés du formulaire, de celui-là à celui-ci : leurs étiquettes, ou le texte d'un bouton seul."""
	found = []
	inside = False
	for row in range(form.rowCount()):
		label = form.itemAt(row, QFormLayout.ItemRole.LabelRole)
		field = form.itemAt(row, QFormLayout.ItemRole.FieldRole)
		spanning = form.itemAt(row, QFormLayout.ItemRole.SpanningRole)
		text = ""
		if (label is not None) and (isinstance(label.widget(), QLabel)):
			text = label.widget().text()
		if (text == "") and (spanning is not None) and (isinstance(spanning.widget(), QPushButton)):
			text = spanning.widget().text()
		if text == start:
			inside = True
		if (inside) and (text != "") and (form.isRowVisible(row)) and ((field is not None) or (spanning is not None)):
			found.append(text)
		if text == end:
			inside = False
	return ", ".join(found)


@then(parsers.parse("la destination montre les champs « {fields} »"))
def destination_fields(context: Context, fields: str) -> None:
	assert _shown_fields(window(context).destinations.form, "Mode d'envoi", "Générer l'implant PHP…") == fields


@when(parsers.parse("je règle le document : « {label} » vaut « {value} »"))
def sets_document(context: Context, label: str, value: str) -> None:
	found = _field(window(context).publications.form, label)
	assert isinstance(found, QComboBox)
	index = found.findText(value)
	assert index >= 0, value
	found.setCurrentIndex(index)


@then(parsers.parse("le document montre les champs « {fields} »"))
def document_fields(context: Context, fields: str) -> None:
	assert _shown_fields(window(context).publications.form, "Nom du fichier", "Template") == fields


@then(
	parsers.parse(
		"le document « {filename} » de la publication « {name} » est enregistrée, en « {encoding} », échappé « {escaping} »"
	)
)
def document_saved(context: Context, filename: str, name: str, encoding: str, escaping: str) -> None:
	documents = _stored(context, model.PUBLICATIONS, name).public["documents"]
	found = next(document for document in documents if document["filename"] == filename)
	assert (found["encoding"], found["escaping"]) == (encoding, escaping)


@then(parsers.parse("le document montre l'échappement « {escaping} » et l'encodage « {encoding} »"))
def document_escaping(context: Context, escaping: str, encoding: str) -> None:
	form = window(context).publications.form
	shown_escaping, shown_encoding = _field(form, "Échappement"), _field(form, "Encodage")
	assert isinstance(shown_escaping, QComboBox) and isinstance(shown_encoding, QComboBox)
	assert (shown_escaping.currentText(), shown_encoding.currentText()) == (escaping, encoding)


@then(
	parsers.parse(
		"la destination « {name} » est enregistrée, à l'adresse « {url} », avec le secret « {secret} » = « {value} »"
	)
)
def destination_saved(context: Context, name: str, url: str, secret: str, value: str) -> None:
	found = _stored(context, model.DESTINATIONS, name)
	assert (found.public["url"], found.secret) == (url, {secret: value})


@then(parsers.parse("le champ « {label} » est vide, et dit « {text} »"))
def empty_field(context: Context, label: str, text: str) -> None:
	found = _field(window(context).destinations.form, label)
	assert isinstance(found, QLineEdit)
	assert (found.text(), found.placeholderText()) == ("", text)


def _stored(context: Context, scope: str, name: str) -> parameters.Parameter:
	return context.scene.parameters(scope, context.key)[name]


@when(parsers.parse("je crée la publication « {name} »"))
def creates_publication(context: Context, name: str) -> None:
	window(context).publications.create_publication(name)


@when(parsers.parse("je coche la destination « {name} »"))
def ticks(context: Context, name: str) -> None:
	window(context).publications.tick_destination(name)


@when(parsers.parse("j'ajoute le document « {filename} », au template « {template} »"))
def adds_document(context: Context, filename: str, template: str) -> None:
	tab = window(context).publications
	tab.add_document(filename)
	tab.template.setPlainText(template)


@when("j'enregistre la publication")
def saves_publication(context: Context) -> None:
	window(context).publications.save()


@then(
	parsers.re(
		r"la publication « (?P<name>[^»]+) » est enregistrée, vers « (?P<destination>[^»]+) », avec les documents"
		r" (?P<files>.+)$"
	)
)
def publication_saved(context: Context, name: str, destination: str, files: str) -> None:
	public = _stored(context, model.PUBLICATIONS, name).public
	filenames = []
	for document in public["documents"]:
		filenames.append(document["filename"])
	assert (public["destinations"], filenames) == ([destination], re.findall(r"« ([^»]+) »", files))


@when(parsers.parse("je règle le template du document : « {template} »"))
def sets_template(context: Context, template: str) -> None:
	window(context).publications.template.setPlainText(template)


@when(parsers.parse("je clique sur « {text} »"))
def clicks(context: Context, text: str) -> None:
	for button in window(context).findChildren(QPushButton):
		if button.text() == text:
			button.click()
			return
	raise AssertionError(text)


@then("la fenêtre a les boutons :")
def buttons_shown(context: Context, datatable: list[list[str]]) -> None:
	shown = []
	for name, _label in datatable:
		button = window(context).findChild(QPushButton, name)
		assert button is not None, name
		shown.append([name, button.text()])
	assert shown == datatable


@then(parsers.parse("l'aperçu montre « {text} »"))
def preview_shows(context: Context, text: str) -> None:
	assert window(context).publications.preview.toPlainText() == text


@then(parsers.parse("l'aperçu dit « {text} »"))
def preview_says(context: Context, text: str) -> None:
	assert text in window(context).publications.preview.toPlainText()


@then(parsers.parse("le résultat dit bientôt « {text} »"))
def result_soon(context: Context, qtbot: QtBot, text: str) -> None:
	"""Le résultat commence par ce texte : un test local y ajoute son répertoire."""
	qtbot.waitUntil(lambda: window(context).result.text().startswith(text), timeout=int(PATIENCE * 1000))


@then(parsers.parse("le résultat dit « {text} »"))
def result_says(context: Context, text: str) -> None:
	assert text in window(context).result.text()


@then(parsers.parse("la portée « {scope} » n'a aucun paramètre"))
def no_parameter(context: Context, scope: str) -> None:
	assert context.scene.parameters(scope, None) == {}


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


@when("je génère l'implant PHP de la destination dans un répertoire")
def generates(context: Context, tmp_path: Path) -> None:
	context.directory = tmp_path / "site"
	context.directory.mkdir()
	found = window(context).destinations.generate_implant(context.directory)
	assert found is not None, window(context).result.text()


def _script(context: Context) -> Path:
	assert context.directory is not None
	(found,) = list(context.directory.iterdir())
	return found


@then("le répertoire a un script « implant_machincast_XXXX.php », XXXX de 4 caractères \\w")
def script_named(context: Context) -> None:
	assert WORDS.match(_script(context).name), _script(context).name


@then(
	parsers.parse(
		"la destination « {name} » est enregistrée, envoyée par l'implant PHP, avec sa clé publique et le nom du script"
	)
)
def implant_saved(context: Context, name: str) -> None:
	public = _stored(context, model.DESTINATIONS, name).public
	assert (public["transport"], public["implant"]) == (model.IMPLANT, _script(context).name)
	assert len(base64.b64decode(public["public_key"])) == 32


@then(
	parsers.parse(
		"la destination « {name} » a, chiffrés, une clé privée et un jeton de 8 caractères \\w, que le script ne"
		" contient pas"
	)
)
def implant_secrets(context: Context, name: str) -> None:
	secret = _stored(context, model.DESTINATIONS, name).secret
	text = _script(context).read_text(encoding="utf-8")
	assert len(base64.b64decode(secret[model.PRIVATE_KEY])) == 32
	assert TOKEN.match(secret[model.IMPLANT_TOKEN])
	assert secret[model.PRIVATE_KEY] not in text


@then("le script embarque la clé publique de la destination et son jeton")
def script_keys(context: Context) -> None:
	stored = _stored(context, model.DESTINATIONS, "site")
	text = _script(context).read_text(encoding="utf-8")
	assert f"'{stored.public['public_key']}'" in text
	assert f"'{stored.secret[model.IMPLANT_TOKEN]}'" in text


@given(
	parsers.re(
		r"la destination « (?P<name>[^»]+) » envoyée par un implant PHP(?P<old> de la version 1)?, servi par PHP"
		r"(?P<directory>, à l'adresse de son répertoire)?$"
	)
)
def served_implant(
	context: Context,
	php_servers: list[subprocess.Popen[bytes]],
	tmp_path: Path,
	name: str,
	directory: str | None,
	old: str | None,
) -> None:
	context.implanted = implant.new_implant()
	context.directory = tmp_path / "site"
	context.directory.mkdir()
	text = implant.script(context.implanted)
	if old is not None:
		text = _first_version(text)
	(context.directory / context.implanted.name).write_text(text, encoding="utf-8")
	address = _serve(php_servers, context.directory)
	secrets = {model.PRIVATE_KEY: context.implanted.private_key, model.IMPLANT_TOKEN: context.implanted.token}
	context.destination = Destination(
		name=name,
		transport=model.IMPLANT,
		url=_implant_url(address, context.implanted.name, directory=directory is not None),
		attempts=1,
		delay=0.0,
		implant=context.implanted.name,
		public_key=context.implanted.public_key,
		secrets=secrets,
	)
	_save(context, model.DESTINATIONS, name, model.destination_public(context.destination), secrets)


def _first_version(text: str) -> str:
	"""Le script tel que l'écrivait le plugin avant https://github.com/dascritch/machincast/issues/781 : sans version, ni
	l'en-tête qui la donne."""
	kept = []
	for line in text.splitlines(keepends=True):
		if "MACHINCAST_IMPLANT_VERSION" not in line:
			kept.append(line)
	return "".join(kept)


@given(
	parsers.parse(
		"la destination « {name} » envoyée par un implant PHP, généré avant que l'implant ne donne sa version"
	)
)
def legacy_implant(context: Context, name: str) -> None:
	"""Enregistrée sans la version de son implant (https://github.com/dascritch/machincast/issues/781)."""
	generated = implant.new_implant()
	secrets = {model.PRIVATE_KEY: generated.private_key, model.IMPLANT_TOKEN: generated.token}
	destination = Destination(
		name=name,
		transport=model.IMPLANT,
		url=f"https://exemple.test/{generated.name}",
		implant=generated.name,
		public_key=generated.public_key,
		secrets=secrets,
	)
	public = model.destination_public(destination)
	del public["implant_version"]
	_save(context, model.DESTINATIONS, name, public, secrets)


@then(parsers.parse("le plugin signale « {text} » dans le menu « Plugins »"))
def plugin_notice(context: Context, text: str) -> None:
	assert machincast_push.notice(_opener(context, "Machin_interface")) == text


@then("le plugin ne signale rien dans le menu « Plugins »")
def no_plugin_notice(context: Context) -> None:
	assert machincast_push.notice(_opener(context, "Machin_interface")) == ""


@then(parsers.parse("la fenêtre dit « {text} »"))
def window_says(context: Context, text: str) -> None:
	assert text in window(context).destinations.implant_note.text()


@then(parsers.parse("le bouton « {text} » est proposé"))
def button_offered(context: Context, text: str) -> None:
	button = window(context).destinations.implant_button
	assert (button.text(), button.isEnabled()) == (text, True)


@then(parsers.parse("la destination « {name} » est enregistrée, avec un implant de la version {version:d}"))
def implant_version_saved(context: Context, name: str, version: int) -> None:
	assert _stored(context, model.DESTINATIONS, name).public["implant_version"] == version


@then(parsers.parse("le script embarque sa version, {version:d}"))
def script_version(context: Context, version: int) -> None:
	assert f"const MACHINCAST_IMPLANT_VERSION = {version};" in _script(context).read_text(encoding="utf-8")


@then("le modèle du script de l'implant a l'empreinte SHA-256 de sa version :")
def script_digest(datatable: list[list[str]]) -> None:
	"""Un script changé sans changer de version ne serait pas signalé à remplacer : sa version, ce qui la justifie et
	l'empreinte de son modèle vont ensemble (https://github.com/dascritch/machincast/issues/781)."""
	digests = {}
	for version, digest in datatable[1:]:
		digests[int(version)] = digest
	assert max(digests) == implant.VERSION
	assert implant.VERSION in implant.CHANGES
	assert hashlib.sha256(implant.PHP.encode("utf-8")).hexdigest() == digests[implant.VERSION], (
		"le modèle du script a changé : augmenter implant.VERSION, le justifier dans implant.CHANGES, noter l'empreinte"
	)


@then(parsers.parse("l'implant répond {code:d}, et donne sa version, {version:d}"))
def implant_gives_version(context: Context, code: int, version: int) -> None:
	assert context.outcome is not None
	assert (context.outcome.status, context.outcome.implant_version) == (code, version), context.outcome


@then(parsers.parse("l'implant répond {code:d}, sans donner sa version"))
def implant_hides_version(context: Context, code: int) -> None:
	assert context.outcome is not None
	assert (context.outcome.status, context.outcome.implant_version) == (code, None), context.outcome


@then(parsers.parse("le répertoire de l'implant contient bientôt « {filename} » : « {content} »"))
def deposited(context: Context, filename: str, content: str) -> None:
	assert context.directory is not None
	path = context.directory / filename

	def written() -> bool:
		return (path.is_file()) and (path.read_text(encoding="utf-8") == content)

	eventually(written, f"{filename} dans {list(context.directory.iterdir())}")


def _crafted(context: Context, deviation: str) -> sending.Outcome:
	"""Un envoi à l'implant, écarté de ce qu'enverrait sa destination comme le dit le scénario."""
	assert (context.destination is not None) and (context.implanted is not None)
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
	return sending.post(f"{context.destination.url}{query}", body, headers, method)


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


# ─── Onglets, noms des destinations, génération de l'implant ───


@then(parsers.re(r"les onglets de la fenêtre sont (?P<names>.+)$"))
def tab_names(context: Context, names: str) -> None:
	tabs = window(context).tabs
	found = []
	for index in range(tabs.count()):
		found.append(tabs.tabText(index))
	assert found == re.findall(r"« ([^»]+) »", names)


@then(parsers.parse("la destination « {name} » est enregistrée, sous le nom « {label} »"))
def destination_label(context: Context, name: str, label: str) -> None:
	assert _stored(context, model.DESTINATIONS, name).public["label"] == label


def _texts(widget: QListWidget) -> list[str]:
	found = []
	for row in range(widget.count()):
		found.append(widget.item(row).text())
	return found


@then(parsers.parse("la liste des destinations montre « {label} »"))
def destination_listed(context: Context, label: str) -> None:
	assert _texts(window(context).destinations.destination_list) == [label]


@then(parsers.parse("la publication propose de cocher « {label} »"))
def destination_offered(context: Context, label: str) -> None:
	assert _texts(window(context).publications.destination_checks) == [label]


@then("le bouton « Générer l'implant PHP… » est inactif")
def generate_disabled(context: Context) -> None:
	assert not window(context).destinations.implant_button.isEnabled()


@then("le répertoire de l'implant est vide")
def empty_directory(context: Context) -> None:
	assert context.directory is not None
	assert list(context.directory.iterdir()) == []


@when("je génère l'implant PHP sans destination dans un répertoire")
def generates_without_destination(context: Context, tmp_path: Path) -> None:
	context.directory = tmp_path / "site"
	context.directory.mkdir()
	assert window(context).destinations.generate_implant(context.directory) is None


@given("un machincast.toml sans clé des secrets, que la fenêtre lit à son ouverture")
def file_without_key(context: Context, tmp_path: Path) -> None:
	context.key = None
	context.configuration_file = tmp_path / "machincast.toml"
	context.configuration_file.write_text(configuration_test().path.read_text(encoding="utf-8"), encoding="utf-8")


@when(parsers.parse("./install.sh écrit dans ce machincast.toml la clé des secrets « {key} »"))
def install_writes_key(context: Context, key: str) -> None:
	assert context.configuration_file is not None
	text = context.configuration_file.read_text(encoding="utf-8")
	context.configuration_file.write_text(f'{text}\n[parameters]\nkey = "{key}"\n', encoding="utf-8")
	context.key = key


def _tab(context: Context, title: str) -> Any:
	if title == "Destinations":
		return window(context).destinations
	return window(context).publications


@then(parsers.re(r"un trait vertical y sépare la liste (?:de la phrase|du formulaire)$"))
def line_shown(context: Context) -> None:
	"""Dans les deux onglets de la fenêtre (https://github.com/dascritch/machincast/issues/996)."""
	for title in ("Destinations", "Publications"):
		row = _tab(context, title).layout()
		line = row.itemAt(1).widget()
		assert (line.frameShape(), line.isHidden()) == (QFrame.Shape.VLine, False)
		assert row.count() == 4


@then(parsers.re(r"l'onglet « (?P<title>[^»]+) » cache son formulaire, et dit « (?P<text>.+) »$"))
def form_hidden(context: Context, title: str, text: str) -> None:
	tab = _tab(context, title)
	assert (tab.editor.isHidden(), tab.empty_hint.isHidden(), tab.empty_hint.text()) == (True, False, text)
	assert not tab.delete_button.isEnabled()


@then(parsers.parse("l'onglet « {title} » montre son formulaire"))
def form_shown(context: Context, title: str) -> None:
	tab = _tab(context, title)
	assert (tab.editor.isHidden(), tab.empty_hint.isHidden(), tab.delete_button.isEnabled()) == (False, True, True)


@when(parsers.parse("j'appuie sur « {button} », puis j'abandonne la saisie par « {text} »"))
def abandons(context: Context, button: str, text: str) -> None:
	click_modal(text)
	clicks(context, button)


@then(parsers.parse("la fenêtre n'a que la publication « {name} », et son document « {filename} »"))
def nothing_else(context: Context, name: str, filename: str) -> None:
	tabs = window(context)
	assert _texts(tabs.destinations.destination_list) == []
	assert _texts(tabs.publications.publication_list) == [name]
	assert _texts(tabs.publications.document_list) == [filename]


# ─── Suppression ───


@when(
	parsers.re(r"je supprime la (?P<kind>destination|publication) choisie, (?P<answer>en confirmant|sans confirmer)$")
)
def deletes(context: Context, monkeypatch: pytest.MonkeyPatch, kind: str, answer: str) -> None:
	def confirm_deletion(_parent: QWidget, _title: str, text: str) -> bool:
		context.question = text
		return answer == "en confirmant"

	monkeypatch.setattr(dialogs, "confirm_deletion", confirm_deletion)
	button = window(context).findChild(QPushButton, f"delete_{kind}")
	assert button is not None
	button.click()


@then("la question posée est :")
def question_asked(context: Context, docstring: str) -> None:
	assert context.question == docstring


def _stored_names(context: Context, scope: str) -> list[str]:
	return sorted(context.scene.parameters(scope, context.key))


@then(parsers.re(r"les destinations enregistrées sont (?P<names>«.+»)$"))
def stored_destinations(context: Context, names: str) -> None:
	assert _stored_names(context, model.DESTINATIONS) == re.findall(r"« ([^»]+) »", names)


@then(parsers.re(r"les publications enregistrées sont (?P<names>«.+»)$"))
def stored_publications(context: Context, names: str) -> None:
	assert _stored_names(context, model.PUBLICATIONS) == re.findall(r"« ([^»]+) »", names)


@then("aucune publication n'est enregistrée")
def no_publication(context: Context) -> None:
	assert _stored_names(context, model.PUBLICATIONS) == []


# ─── Test local et « Tester la destination » ───


@given("le répertoire des tests locaux dans le répertoire du scénario")
def local_root(context: Context, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	context.local_root = tmp_path / "tmp"
	monkeypatch.setattr(sending, "LOCAL_ROOT", context.local_root)


@given(parsers.parse("la destination « {name} », en test local"))
def local_destination(context: Context, name: str) -> None:
	context.destination = Destination(name, transport=model.LOCAL, attempts=1, delay=0.0)
	_save(context, model.DESTINATIONS, name, model.destination_public(context.destination), {})


@when(parsers.parse("la destination « {name} » reçoit le document « {filename} »"))
def receives_document(context: Context, name: str, filename: str) -> None:
	assert (context.destination is not None) and (context.destination.name == name)
	context.outcome = sending.attempt(context.destination, (Rendered(filename, "application/xml", b"<x/>"),))


@then(parsers.parse("l'envoi échoue, en disant « {reason} »"))
def sending_fails(context: Context, reason: str) -> None:
	assert context.outcome is not None
	assert (context.outcome.success, reason in context.outcome.reason) == (False, True), context.outcome


@then(parsers.parse("le répertoire des tests locaux n'a pas de « {filename} »"))
def nowhere(context: Context, filename: str) -> None:
	assert context.local_root is not None
	assert list(context.local_root.parent.rglob(filename)) == []


def _local(name: str) -> Path:
	return sending.local_directory(Destination(name))


@then(parsers.parse("le répertoire local de « {name} » contient bientôt « {filename} » : « {content} »"))
def locally_written(name: str, filename: str, content: str) -> None:
	path = _local(name) / filename

	def written() -> bool:
		return (path.is_file()) and (path.read_text(encoding="utf-8") == content)

	eventually(written, f"{path}")


def _trial(path: Path) -> bool:
	"""Le document d'essai de « Tester la destination » est là."""
	return (path.is_file()) and (json.loads(path.read_text(encoding="utf-8"))["machincast"] == "test")


@then(parsers.parse("le répertoire local de « {name} » contient bientôt le document d'essai « {filename} »"))
def local_trial(name: str, filename: str) -> None:
	eventually(lambda: _trial(_local(name) / filename), f"{_local(name) / filename}")


@then(parsers.parse("le répertoire de l'implant contient bientôt le document d'essai « {filename} »"))
def implant_trial(context: Context, filename: str) -> None:
	assert context.directory is not None
	directory = context.directory
	eventually(lambda: _trial(directory / filename), f"{directory / filename}")


@then(parsers.parse("le serveur a reçu « {path} », le document d'essai"))
def received_trial(receiver: Receiver, path: str) -> None:
	def arrived() -> bool:
		return any(json.loads(body)["machincast"] == "test" for body in _bodies(receiver, path))

	eventually(arrived, f"{path} : {_bodies(receiver, path)}")


def _implant_url(address: str, name: str, *, directory: bool) -> str:
	"""L'adresse du script, ou celle de son répertoire seul, l'erreur courante."""
	if directory:
		return f"{address}/"
	return f"{address}/{name}"


@then("le nom du script se sélectionne dans la fenêtre")
def selectable_name(context: Context) -> None:
	note = window(context).destinations.implant_note
	assert _script(context).name in note.text()
	assert note.textInteractionFlags() & Qt.TextInteractionFlag.TextSelectableByMouse


@then("le presse-papiers contient le nom du script")
def clipboard(context: Context) -> None:
	assert QGuiApplication.clipboard().text() == _script(context).name


@then("le résultat dit le nom du script")
def result_names_script(context: Context) -> None:
	assert context.implanted is not None
	assert context.implanted.name in window(context).result.text()


# ─── Grille antenne (https://github.com/dascritch/machincast/issues/303) ───


def _at(day: str, hour: str) -> datetime:
	return datetime.fromisoformat(f"{day}T{hour}").replace(tzinfo=PARIS)


@given("la grille :")
def grid(context: Context, datatable: list[list[str]]) -> None:
	shows = []
	for number, (name, priority, start, end) in enumerate(datatable[1:]):
		begins = datetime.fromisoformat(start.strip()).replace(tzinfo=PARIS)
		shows.append(
			Show(
				name=name.strip(),
				public_name=name.strip(),
				internal_name=name.strip(),
				priority=priority.strip(),
				start=begins,
				end=datetime.fromisoformat(end.strip()).replace(tzinfo=PARIS),
				event=number + 1,
				uid=f"{number + 1}-{begins:%Y%m%d%H%M}@machincast",
			)
		)
	context.antenna = dataclasses.replace(context.antenna, shows=tuple(shows))


@when(parsers.parse("le document « {filename} » de type « {content_type} » est rendu :"))
def document_rendered(context: Context, filename: str, content_type: str, docstring: str) -> None:
	document = Document(filename, docstring, content_type=content_type)
	context.rendered = rendering.render_document(document, context.antenna)


@when(parsers.parse("le template est rendu avec l'échappement « {mode} » :"))
def rendered_escaped(context: Context, mode: str, docstring: str) -> None:
	escaping = {"aucun": model.NO_ESCAPING, "minimal": model.MINIMAL_ESCAPING, "étendu": model.EXTENDED_ESCAPING}[mode]
	try:
		context.document = rendering.render(docstring, context.antenna, escaping=escaping)
	except rendering.RenderingError as error:
		context.error = error


@when(parsers.parse("le document « {filename} » de type « {content_type} », en {encoding}, est rendu :"))
def document_encoded(context: Context, filename: str, content_type: str, encoding: str, docstring: str) -> None:
	document = Document(filename, docstring, content_type=content_type, encoding=encoding)
	context.rendered = rendering.render_document(document, context.antenna)
	context.rendered_document = document


@then(parsers.parse("le contenu du document rendu est {octets}"))
def rendered_bytes(context: Context, octets: str) -> None:
	assert context.rendered is not None
	assert context.rendered.content.hex() == octets


@then(parsers.parse("le document rendu se relit « {text} »"))
def rendered_reread(context: Context, text: str) -> None:
	assert context.rendered is not None
	assert charsets.decode(context.rendered.content, context.rendered_document.encoding) == text


@then("le document rendu a ses lignes finies par CRLF, et aucune de plus de 75 octets")
def folded(context: Context) -> None:
	assert context.rendered is not None
	content = context.rendered.content
	assert content.endswith(b"\r\n"), content
	lines = content.split(b"\r\n")[:-1]
	for line in lines:
		assert (b"\n" not in line) and (len(line) <= rendering.FOLD), line


@then(parsers.parse("le document rendu, déplié, contient « {text} »"))
def unfolded_contains(context: Context, text: str) -> None:
	assert context.rendered is not None
	unfolded = context.rendered.content.decode("utf-8").replace("\r\n ", "")
	assert text in unfolded, unfolded


EVERY_DAY = frozenset(range(len(DAYS)))


def _add_event(
	context: Context, event: tuple[str, str | None, Priority], start: datetime, end: datetime, days: frozenset[int]
) -> None:
	name, public, priority = event
	context.events[name] = context.scene.add_event(Event(0, name, priority, start, end, days, NEVER), public)


@given(
	parsers.parse(
		"dans la grille, l'émission « {name} », au nom public « {public} », chaque jour de {start} à {end}, depuis le {day}"
	)
)
def daily_show(context: Context, name: str, public: str, start: str, end: str, day: str) -> None:
	_add_event(context, (name, public, Priority.SHOW), _at(day, start), _at(day, end), EVERY_DAY)


@given(parsers.parse("dans la grille, l'émission « {name} » a sa session du {day} annulée"))
def skipped(context: Context, name: str, day: str) -> None:
	context.scene.skip(context.events[name], date.fromisoformat(day))


@given(parsers.parse("dans la grille, le spécial « {name} », le {day} de {start} à {end}"))
def special(context: Context, name: str, day: str, start: str, end: str) -> None:
	_add_event(context, (name, None, Priority.SPECIAL), _at(day, start), _at(day, end), frozenset())


@given(parsers.parse("dans la grille, le fil musical « {name} », chaque jour de {start} à {end}"))
def feed(context: Context, name: str, start: str, end: str) -> None:
	day = NOW.date().isoformat()
	_add_event(context, (name, None, Priority.BACKGROUND_PROGRAMMING), _at(day, start), _at(day, end), EVERY_DAY)


@when(parsers.parse("Machin cast lit la grille, le {day} à {hour}"))
def grid_reread(context: Context, day: str, hour: str) -> None:
	context.clock = FixedClock(_at(day, hour))
	if context.pusher is not None:
		context.pusher.clock = context.clock
	pusher(context).push(model.GRID)


@then(parsers.parse("le répertoire local de « {name} » contient bientôt « {filename} » :"))
def locally_written_lines(name: str, filename: str, docstring: str) -> None:
	path = _local(name) / filename

	def written() -> bool:
		return (path.is_file()) and (path.read_text(encoding="utf-8").removesuffix("\n") == docstring)

	eventually(written, f"{path}")


@then(parsers.parse("le répertoire local de « {name} » a bientôt « {filename} », qui contient :"))
def locally_written_parts(name: str, filename: str, datatable: list[list[str]]) -> None:
	"""https://github.com/dascritch/machincast/issues/715"""
	path = _local(name) / filename
	eventually(path.is_file, f"{path}")
	text = path.read_text(encoding="utf-8")
	for (part,) in datatable[1:]:
		assert part.strip() in text, part


@then(parsers.parse("« {filename} » de « {name} » contient {count:d} fois « {text} »"))
def text_count(filename: str, name: str, count: int, text: str) -> None:
	"""https://github.com/dascritch/machincast/issues/761"""
	assert (_local(name) / filename).read_text(encoding="utf-8").count(text) == count


@then(parsers.parse("« {filename} » de « {name} » ne contient pas « {text} »"))
def without_text(filename: str, name: str, text: str) -> None:
	"""https://github.com/dascritch/machincast/issues/760"""
	assert text not in (_local(name) / filename).read_text(encoding="utf-8")


@then(parsers.parse("« {filename} » de « {name} » n'a pas de script"))
def without_script(filename: str, name: str) -> None:
	assert "<script" not in (_local(name) / filename).read_text(encoding="utf-8")


@when(parsers.parse("j'ajoute un document du modèle « {label} »"))
def adds_example(context: Context, label: str) -> None:
	window(context).publications.add_document_from(label)


@then(parsers.parse("le document ajouté est « {filename} », de type « {content_type} »"))
def example_added(context: Context, filename: str, content_type: str) -> None:
	tab = window(context).publications
	assert (tab.filename.text(), tab.content_type.currentText()) == (filename, content_type)


@when(parsers.parse("je règle le déclencheur « {label} »"))
def sets_trigger(context: Context, label: str) -> None:
	combo = window(context).publications.trigger
	index = combo.findText(label)
	assert index >= 0, label
	combo.setCurrentIndex(index)


@then(parsers.parse("la publication « {name} » est enregistrée, déclenchée par « {trigger} », sur {days:d} jours"))
def trigger_saved(context: Context, name: str, trigger: str, days: int) -> None:
	public = _stored(context, model.PUBLICATIONS, name).public
	assert (public["trigger"], public["days"]) == (trigger, days)


@when(parsers.parse("je règle la grille publiée sur {days:d} jours"))
def sets_days(context: Context, days: int) -> None:
	window(context).publications.days.setValue(days)


@then(parsers.parse("le champ « {label} » est masqué"))
def hidden_field(context: Context, label: str) -> None:
	tab = window(context).publications
	assert not tab.form.isRowVisible(_field(tab.form, label))


@then(parsers.parse("le champ « {label} » montre « {text} »"))
def field_shows(context: Context, label: str, text: str) -> None:
	tab = window(context).publications
	found = _field(tab.form, label)
	assert tab.form.isRowVisible(found)
	assert isinstance(found, QSpinBox)
	assert found.text() == text


def _colouring(context: Context, colours: dict[str, str], by_priority: dict[str, str]) -> Callable[[Any], str | None]:
	"""La réponse d'un plugin au point « grid.event_colour » : la couleur d'un événement, par son nom interne, sinon
	celle de sa priorité."""

	def answer(data: Any) -> str | None:
		event = data.get("event")
		if (event is not None) and (context.name_of(event) in colours):
			return colours[str(context.name_of(event))]
		return by_priority.get(str(data.get("priority")))

	return answer


@given(parsers.re(r"un plugin qui colore (?P<pairs>(?:« [^»]+ » en « [^»]+ »(?:, )?)+), et rien d'autre$"))
def colouring_events(context: Context, pairs: str) -> None:
	colours = dict(re.findall(r"« ([^»]+) » en « ([^»]+) »", pairs))
	plugins.active().points.subscribe("couleurs", EVENT_COLOUR, _colouring(context, colours, {}))


@given(parsers.parse("un plugin qui colore les émissions en « {show} » et les spéciaux en « {special} »"))
def colouring_priorities(context: Context, show: str, special: str) -> None:
	plugins.active().points.subscribe(
		"couleurs", EVENT_COLOUR, _colouring(context, {}, {"show": show, "special": special})
	)


# ─── Métadonnées (https://github.com/dascritch/machincast/issues/649) ───


@given(parsers.parse("un plugin qui donne à « {name} » le podcast « {value} », et rien d'autre"))
def giving_metadata(context: Context, name: str, value: str) -> None:
	def answer(data: Any) -> dict[str, str]:
		event = data.get("event")
		if event is None:
			return {"podcast": "", "sponsor": ""}
		if context.name_of(event) == name:
			return {"podcast": value}
		return {}

	plugins.active().points.subscribe("metadata", EVENT_METADATA, answer)


@given(parsers.parse("un plugin qui donne le champ de métadonnées « {field} » :"))
def giving_field(context: Context, field: str, datatable: list[list[str]]) -> None:
	"""Le plugin des métadonnées, imité : la valeur du champ de chaque événement, par son nom interne
	(https://github.com/dascritch/machincast/issues/761)."""
	values = {}
	for name, value in datatable[1:]:
		values[name] = value

	def answer(data: Any) -> dict[str, str]:
		event = data.get("event")
		if event is None:
			return {field: ""}
		return {field: values.get(str(context.name_of(event)), "")}

	plugins.active().points.subscribe("metadata", EVENT_METADATA, answer)


@given(parsers.parse("un plugin qui donne à la radio le podcast « {value} »"))
def station_metadata(value: str) -> None:
	def answer(data: Any) -> dict[str, str]:
		if data.get("event") is None:
			return {"podcast": value}
		return {}

	plugins.active().points.subscribe("metadata", EVENT_METADATA, answer)


@given("l'antenne d'exemple")
def sample_antenna(context: Context) -> None:
	context.antenna = antenna.sample(NOW)


# ─── Rediffusions (https://github.com/dascritch/machincast/issues/664) ───


@given(parsers.parse("un plugin qui fait rejouer à « {rerun} » la session de « {source} » de la veille"))
def replaying(context: Context, rerun: str, source: str) -> None:
	"""Le plugin des rediffusions, imité : l'occurrence rejoue la session de la veille de sa source."""
	rerun_id = context.events[rerun]
	source_id = context.events[source]

	def replays(event: Event, day: date) -> Replay | None:
		if event.id != rerun_id:
			return None
		return Replay(source_id, day - timedelta(days=1), sounds=True)

	found = Substitution(lambda _event: frozenset(), lambda _event, _day: None, replaying=replays)
	plugins.active().points.subscribe("rediffusion", SUBSTITUTIONS, lambda _data: found)


@then(parsers.parse("le fichier local « {filename} » de « {name} » contient la ligne « {line} »"))
def local_line(name: str, filename: str, line: str) -> None:
	path = _local(name) / filename

	def written() -> bool:
		return (path.is_file()) and (line in path.read_text(encoding="utf-8").splitlines())

	eventually(written, f"{path}")


def _box(context: Context, label: str) -> QCheckBox:
	tab = window(context).publications
	for box in tab.findChildren(QCheckBox):
		if box.text() == label:
			return box
	raise AssertionError(label)


@then(parsers.parse("la case « {label} » est masquée"))
def box_hidden(context: Context, label: str) -> None:
	tab = window(context).publications
	assert not tab.form.isRowVisible(_box(context, label))


@when(parsers.re(r"je (?P<gesture>coche|décoche) « (?P<label>.+) »$"))
def tick_box(context: Context, gesture: str, label: str) -> None:
	box = _box(context, label)
	assert window(context).publications.form.isRowVisible(box)
	box.setChecked(gesture == "coche")


@then(parsers.parse("la publication « {name} » est enregistrée, et signale les rediffusions"))
def reruns_saved(context: Context, name: str) -> None:
	assert _stored(context, model.PUBLICATIONS, name).public["reruns"] is True


@then(parsers.parse("l'aperçu ne dit pas « {text} »"))
def preview_silent(context: Context, text: str) -> None:
	preview = window(context).publications.preview.toPlainText()
	assert (preview != "") and (text not in preview), preview
