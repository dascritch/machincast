"""Scénarios des métadonnées des émissions et de la radio (https://github.com/dascritch/machincast/issues/649), et de
leurs règles (https://github.com/dascritch/machincast/issues/915).

Ceux des règles (metadata_rules.feature) se jouent sur des métadonnées en mémoire, sans PostgreSQL. Pour les autres, les
connexions du plugin vont à la base de test (fixture test_database). Les images se choisissent dans le répertoire du
scénario, le sélecteur remplacé ; la liste des fichiers créés est celle du scénario (fixture created_files_list).
"""

import json
import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from zoneinfo import ZoneInfo

import machincast_metadata
import pytest
from machincast_metadata import section, settings
from machincast_metadata.catalogue import LIFETIME, Catalogue
from machincast_metadata.fields import Field
from machincast_metadata.metadata_postgres import PostgresMetadata
from machincast_metadata.metadata_repository import MetadataRepository
from machincast_metadata.section import MetadataSection
from machincast_metadata.settings import NAME_COLUMN, VALUE_COLUMN, MetadataSettings
from metadata_doubles import InMemoryMetadata, unreachable
from PySide6.QtWidgets import QCheckBox, QComboBox, QFormLayout, QGroupBox
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot
from tests.database_fixtures import configuration_test, sample_database_parameters

from conftest import PLUGIN
from machincast import created_files, database, plugins
from machincast.clock import FixedClock
from machincast.database import Role, open_connection
from machincast.interface.card import Refusal
from machincast.interface.event_card import EventCard
from machincast.interface.event_ports_postgres import event_ports
from machincast.plugins.repository import Opener
from machincast.shared import metadata
from machincast.shared.grid_postgres import PostgresGrid

scenarios(
	str(PLUGIN / "tests" / "features" / "metadata.feature"),
	str(PLUGIN / "tests" / "features" / "metadata_rules.feature"),
)

Connection = Any
KINDS = {"url": "url", "text": "text", "image": "image", "email": "email"}
YES = {"oui": True, "non": False}
PICTURE = (
	b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00"
	b"\x00\x00\rIDATx\x9cc\xf8\xcf\xc0\xf0\x1f\x00\x05\x00\x01\xff\x89\x99=\x1d\x00\x00\x00\x00IEND\xaeB`\x82"
)
"""Une image PNG d'un pixel."""


def _connect() -> Connection:
	return _connect_as(Role.INTERFACE)


def _connect_as(role: Role) -> Connection:
	socket, name = sample_database_parameters()
	return open_connection(socket, name, role)


@dataclass
class Clock:
	now: float = 1000.0

	def __call__(self) -> float:
		return self.now


@dataclass
class Context:
	stored: MetadataRepository = field(default_factory=InMemoryMetadata)
	"""Les métadonnées du scénario : en mémoire, ou dans la base de test."""
	open_metadata: Opener[MetadataRepository] = unreachable
	"""De quoi les ouvrir, comme le font le catalogue et la fenêtre."""
	events: dict[str, int] = field(default_factory=dict)
	"""L'identifiant de chaque événement, par nom."""
	catalogue: Catalogue | None = None
	clock: Clock = field(default_factory=Clock)
	section: MetadataSection | None = None
	connection: Connection | None = None
	changes: list[None] = field(default_factory=list)
	window: MetadataSettings | None = None
	card: EventCard | None = None
	points: list[str] = field(default_factory=list)
	documents: Path | None = None
	chosen: Path | None = None
	original: bytes = b""
	copy: Path | None = None


@pytest.fixture
def context(qtbot: QtBot) -> Iterator[Context]:
	found = Context()
	yield found
	if found.window is not None:
		found.window.close()
	if found.card is not None:
		found.card.close()
	if found.connection is not None:
		found.connection.close()


class _Plugin:
	"""Un plugin chargé, abonné aux points du binaire, ou qui note seulement ses abonnements."""

	def __init__(self, executable: str, noted: list[str] | None = None) -> None:
		self.context = SimpleNamespace(executable=executable, configuration=configuration_test())
		self.noted = noted

	def on(self, point: str, function: Any) -> None:
		if self.noted is not None:
			self.noted.append(point)
			return
		plugins.active().points.subscribe("metadata", point, function)

	def repository(self, build: Any) -> Any:
		plugins.active().points.repository("metadata", build)
		return plugins.opener(self.context, build)  # type: ignore[arg-type]


@pytest.fixture
def test_database(monkeypatch: pytest.MonkeyPatch) -> None:
	"""Les connexions du plugin vont à la base de test, au rôle demandé : jamais à la base de production."""

	def opened(_socket: object, _database: object, role: Role) -> Connection:
		return _connect_as(role)

	monkeypatch.setattr(database, "open_connection", opened)


def _names(text: str) -> list[str]:
	return re.findall(r"« ([^»]*) »", text)


def _section(context: Context) -> MetadataSection:
	assert context.section is not None
	return context.section


def _window(context: Context) -> MetadataSettings:
	assert context.window is not None
	return context.window


def _picture(tmp_path: Path, name: str) -> Path:
	path = tmp_path / "images" / name
	path.parent.mkdir(exist_ok=True)
	path.write_bytes(PICTURE)
	return path


def _choosing(monkeypatch: pytest.MonkeyPatch, chosen: Path) -> None:
	"""Le sélecteur d'images rend cette image."""
	monkeypatch.setattr(section, "choose_image", lambda _parent: chosen)


# ─── Étant donné ───────────────────────────────────────────


@given("des métadonnées en mémoire")
def in_memory(context: Context) -> None:
	stored = InMemoryMetadata()
	context.stored, context.open_metadata = stored, stored.opened


@given("les événements en mémoire :")
def events_in_memory(context: Context, datatable: list[list[str]]) -> None:
	assert isinstance(context.stored, InMemoryMetadata)
	for number, (name, priority) in enumerate(datatable[1:], start=1):
		context.events[name.strip()] = number
		if priority.strip() == "show":
			context.stored.add_show(number)


@given("les événements :")
def events(empty_database: Connection, context: Context, datatable: list[list[str]]) -> None:
	context.stored = PostgresMetadata(empty_database)
	for name, priority in datatable[1:]:
		empty_database.execute(
			"INSERT INTO events (internal_name, priority, starts_at, ends_at) VALUES (%s, %s, %s, %s)",
			(name.strip(), priority.strip(), "2026-11-23 10:00+01", "2026-11-23 11:00+01"),
		)
	for identifier, name in empty_database.execute("SELECT id, internal_name FROM events").fetchall():
		context.events[str(name)] = int(identifier)


@given("les champs :")
def fields_given(context: Context, datatable: list[list[str]]) -> None:
	found = []
	for name, kind, inherit, value in datatable[1:]:
		found.append(Field(name.strip(), KINDS[kind.strip()], YES[inherit.strip()], value.strip()))
	context.stored.save(found, None)


@given(parsers.parse("les métadonnées de « {name} » : {values}"))
@when(parsers.parse("les métadonnées de « {name} » deviennent {values}"))
def values_given(context: Context, name: str, values: str) -> None:
	context.stored.write_values(context.events[name], json.loads(values))


@given(parsers.parse("le plugin des métadonnées, chargé dans « {executable} »"))
def loaded(test_database: None, executable: str) -> None:
	machincast_metadata.register(_Plugin(executable))  # type: ignore[arg-type]


@given("le répertoire des documents réglé")
def directory_set(context: Context, tmp_path: Path) -> None:
	context.documents = tmp_path / "documents"
	context.stored.save(context.stored.fields(), context.documents)


@given("la liste des fichiers créés par MachinCast")
def listing(monkeypatch: pytest.MonkeyPatch, created_files_list: Path) -> None:
	monkeypatch.setattr(created_files, "LIST", created_files_list)


# ─── Quand ─────────────────────────────────────────────────


@when(parsers.parse("le plugin des métadonnées s'enregistre dans « {executable} »"))
def register(context: Context, executable: str) -> None:
	machincast_metadata.register(_Plugin(executable, context.points))  # type: ignore[arg-type]


@when("le catalogue est lu")
def catalogue_read(context: Context) -> None:
	context.catalogue = Catalogue(context.open_metadata, context.clock)
	context.catalogue.answer({})


def _catalogue(context: Context) -> Catalogue:
	assert context.catalogue is not None
	return context.catalogue


@when(parsers.parse("{seconds:d} secondes passent"))
def elapse(context: Context, seconds: int) -> None:
	context.clock.now += seconds


@when("le catalogue apprend un enregistrement")
def forget(context: Context) -> None:
	_catalogue(context).forget()


@when("la base devient injoignable et que 30 secondes passent")
def base_lost(context: Context) -> None:
	_catalogue(context).open_metadata = unreachable
	context.clock.now += LIFETIME


@when("la base répond de nouveau")
def base_back(context: Context) -> None:
	_catalogue(context).open_metadata = context.open_metadata


@when(parsers.parse("l'encadré « Métadonnées » de « {name} » s'ouvre"))
def open_section(context: Context, qtbot: QtBot, name: str) -> None:
	context.section = MetadataSection(context.stored)
	qtbot.addWidget(context.section)
	context.section.changed.connect(lambda: context.changes.append(None))
	identifier = context.events[name]
	context.section.read(identifier)
	context.section.setProperty("event", identifier)


def _row(context: Context, name: str) -> section.Row:
	for row in _section(context).rows:
		if row.field.name == name:
			return row
	raise LookupError(name)


@when(parsers.re(r"je saisis « ?(?P<text>[^»]*?) ?» dans « (?P<name>[^»]+) »"))
def type_in(context: Context, text: str, name: str) -> None:
	_row(context, name).editor.setText(text)


@when(parsers.parse("je choisis l'image « {file} » pour « {name} »"))
def choose_for_event(context: Context, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, file: str, name: str) -> None:
	context.chosen = _picture(tmp_path, file)
	context.original = context.chosen.read_bytes()
	_choosing(monkeypatch, context.chosen)
	chosen_row = _row(context, name)
	section_widget = _section(context)
	section_widget._choose(chosen_row)


def _write(context: Context) -> None:
	section_widget = _section(context)
	section_widget.write(int(section_widget.property("event")))


@when("l'encadré s'enregistre")
def write_section(context: Context) -> None:
	_write(context)


@when(parsers.parse("j'ouvre la fiche de l'événement « {name} »"))
def open_card(context: Context, qtbot: QtBot, name: str) -> None:
	context.connection = _connect()
	clock = FixedClock(datetime(2026, 11, 24, 10, tzinfo=ZoneInfo("Europe/Paris")))
	context.card = EventCard(
		event_ports(context.connection, PostgresGrid(context.connection, None)), context.events[name], clock
	)
	qtbot.addWidget(context.card)
	context.card.load()
	context.card.show()
	context.section = _card_section(context)


def _card(context: Context) -> EventCard:
	assert context.card is not None
	return context.card


def _card_section(context: Context) -> MetadataSection:
	found = _card(context).findChild(MetadataSection, "metadata")
	assert isinstance(found, MetadataSection)
	return found


@when("j'enregistre la fiche de l'événement")
def save_card(context: Context) -> None:
	assert _card(context).save()


@when(parsers.parse("je choisis la priorité « {text} » dans la fiche"))
def choose_priority(context: Context, text: str) -> None:
	box = _card(context).ui.priority
	index = box.findText(text)
	assert index >= 0, text
	box.setCurrentIndex(index)


@when(parsers.re(r"j'ouvre la fenêtre des métadonnées(?P<how>, sans base| du plugin chargé)?$"))
def open_window(context: Context, qtbot: QtBot, how: str | None) -> None:
	if how == ", sans base":
		context.open_metadata = unreachable
	context.window = MetadataSettings(context.open_metadata)
	if how == " du plugin chargé":
		answers = plugins.active().points.collect("interface.plugin_window", {"parent": None})
		assert len(answers) == 1, answers
		window = answers[0][1]
		assert isinstance(window, MetadataSettings), window
		context.window = window
	qtbot.addWidget(context.window)


def _add(context: Context, name: str, kind: str) -> int:
	window = _window(context)
	window.commands["add"].click()
	row = window.table.currentRow()
	named = window.table.item(row, NAME_COLUMN)
	assert named is not None
	named.setText(name)
	chooser = window.table.cellWidget(row, 1)
	assert isinstance(chooser, QComboBox)
	chooser.setCurrentIndex(chooser.findText(kind))
	return row


@when(parsers.parse("j'ajoute le champ « {name} », de type « {kind} », qui prend la valeur de la radio « {value} »"))
def add_inheriting(context: Context, name: str, kind: str, value: str) -> None:
	row = _add(context, name, kind)
	window = _window(context)
	inherit = window.table.cellWidget(row, 2)
	assert isinstance(inherit, QCheckBox)
	inherit.setChecked(True)
	item = window.table.item(row, VALUE_COLUMN)
	assert item is not None
	item.setText(value)


@when(parsers.parse("j'ajoute le champ « {name} », de type « {kind} », sans valeur de la radio"))
def add_plain(context: Context, name: str, kind: str) -> None:
	_add(context, name, kind)


@when("je choisis le répertoire des documents")
def choose_directory(context: Context, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
	context.documents = tmp_path / "documents"
	chosen = context.documents
	monkeypatch.setattr(settings, "choose_directory", lambda _parent, _departure: chosen)
	_window(context).commands["choose_directory"].click()


@when(parsers.parse("je choisis l'image « {file} » pour la radio"))
def choose_for_station(context: Context, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, file: str) -> None:
	context.chosen = _picture(tmp_path, file)
	_choosing(monkeypatch, context.chosen)
	_window(context).commands["choose_image"].click()


@when(parsers.parse("je retire le champ « {name} »"))
def remove_field(context: Context, name: str) -> None:
	window = _window(context)
	for row in range(window.table.rowCount()):
		item = window.table.item(row, NAME_COLUMN)
		if (item is not None) and (item.text() == name):
			window.table.selectRow(row)
	window.commands["remove"].click()


@then(parsers.parse("le bouton « Enregistrer » de la fenêtre des métadonnées est {state}"))
def save_state(context: Context, state: str) -> None:
	assert _window(context).commands["save"].isEnabled() == (state == "disponible")


@when("la fenêtre des métadonnées perd la base")
def window_loses_base(context: Context) -> None:
	_window(context).open_metadata = unreachable


@when("j'enregistre la fenêtre des métadonnées")
def save_window(context: Context) -> None:
	_window(context).save()


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.re(r"il s'abonne seulement à ?(?P<points>.*)$"))
def subscribed(context: Context, points: str) -> None:
	assert context.points == _names(points)


@then(parsers.parse("les métadonnées de « {name} » sont {expected}"))
@given(parsers.parse("les métadonnées de « {name} » sont {expected}"))
def event_metadata(context: Context, name: str, expected: str) -> None:
	assert metadata.event_metadata(context.events[name]) == json.loads(expected)


@then(parsers.parse("les champs de métadonnées sont {expected}"))
def station_fields(expected: str) -> None:
	assert metadata.fields() == json.loads(expected)


@then(parsers.re(r"il a les lignes (?P<names>.+)$"))
def rows(context: Context, names: str) -> None:
	found = []
	for row in _section(context).rows:
		found.append(row.field.name)
	assert found == _names(names)


@then(parsers.parse("« {name} » montre, grisée, « {text} »"))
def placeholder(context: Context, name: str, text: str) -> None:
	editor = _row(context, name).editor
	assert (editor.text(), editor.placeholderText()) == ("", text)


@then(parsers.parse("« {name} » contient « {text} »"))
def contains(context: Context, name: str, text: str) -> None:
	assert _row(context, name).editor.text() == text


@then("la fiche n'est pas modifiée")
def unmodified(context: Context) -> None:
	assert context.changes == []


@then("la fiche est modifiée")
def modified(context: Context) -> None:
	assert context.changes != []


@then(parsers.parse("les valeurs de « {name} » sont {expected}"))
def values_are(context: Context, name: str, expected: str) -> None:
	assert context.stored.values(context.events[name]) == json.loads(expected)


@then(parsers.parse("le catalogue donne à « {name} » {expected}"))
def catalogue_answers(context: Context, name: str, expected: str) -> None:
	assert _catalogue(context).answer({"event": context.events[name]}) == json.loads(expected)


@then(parsers.parse("le catalogue donne, sans événement, {expected}"))
def catalogue_fields(context: Context, expected: str) -> None:
	assert _catalogue(context).answer({"event": None}) == json.loads(expected)


@then(parsers.parse("l'encadré refuse l'enregistrement : « {message} »"))
def refused(context: Context, message: str) -> None:
	with pytest.raises(Refusal) as refusal:
		_write(context)
	assert str(refusal.value) == message


@then(parsers.parse("« {name} » a pour « {field_name} » la copie « {copy} » du répertoire des documents"))
def copied(context: Context, name: str, field_name: str, copy: str) -> None:
	assert context.documents is not None
	identifier = context.events[name]
	expected = context.documents / copy.replace(f"<{name}>", str(identifier))
	assert context.stored.values(identifier)[field_name] == str(expected)
	context.copy = expected


@then("la copie est identique à l'image choisie, qui n'a pas changé")
def identical(context: Context) -> None:
	copy = context.copy
	assert (copy is not None) and (context.chosen is not None)
	assert copy.read_bytes() == context.chosen.read_bytes() == context.original


@then("la copie est dans la liste des fichiers créés par MachinCast")
def listed(context: Context, created_files_list: Path) -> None:
	copy = context.copy
	assert copy is not None
	assert created_files.listed(copy, created_files_list)


@then(parsers.parse("la ligne sous « Secours d'un stream tombé » est l'encadré « {title} », montré"))
def card_row(context: Context, title: str) -> None:
	card = _card(context)
	form = card.ui.form
	stream_row, _role = form.getWidgetPosition(card.ui.stream_fallback)
	item = form.itemAt(stream_row + 1, QFormLayout.ItemRole.SpanningRole)
	assert item is not None
	group = item.widget()
	assert isinstance(group, QGroupBox)
	assert (group.title(), group.isHidden()) == (title, False)


@then("la section du plugin est cachée : la liste de lecture n'est pas décalée")
def section_hidden(context: Context) -> None:
	card = _card(context)
	found = _card_section(context)
	assert found.isHidden()
	assert card.ui.lists.indexOf(found) == 0


@then(parsers.parse("l'encadré « {title} » est caché"))
def group_hidden(context: Context, title: str) -> None:
	group = _card_section(context).group
	assert (group.title(), group.isHidden()) == (title, True)


@then(parsers.parse("la fenêtre dit « {message} »"))
def says(context: Context, message: str) -> None:
	assert _window(context).message.text() == message


@then("les champs enregistrés sont :")
def fields_saved(context: Context, datatable: list[list[str]]) -> None:
	expected = []
	for name, kind, inherit, value in datatable[1:]:
		expected.append((name.strip(), KINDS[kind.strip()], YES[inherit.strip()], value.strip()))
	found = []
	for stored in context.stored.fields():
		found.append((stored.name, stored.kind, stored.inherit, stored.value))
	assert found == expected


@then("le répertoire des documents est enregistré")
def directory_saved(context: Context) -> None:
	assert context.stored.directory() == context.documents


@then("aucun champ n'est enregistré")
def no_field(context: Context) -> None:
	assert context.stored.fields() == []


@then(parsers.parse("le champ « {name} » a pour valeur de la radio la copie « {copy} » du répertoire des documents"))
def station_copy(context: Context, name: str, copy: str) -> None:
	assert context.documents is not None
	found = {}
	for stored in context.stored.fields():
		found[stored.name] = stored.value
	assert found[name] == str(context.documents / copy)
	assert (context.documents / copy).read_bytes() == PICTURE
