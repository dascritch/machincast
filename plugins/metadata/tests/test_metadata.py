"""Scénarios des métadonnées des émissions et de la radio (https://github.com/dascritch/machincast/issues/649).

Les connexions du plugin vont à la base de test (fixture test_database) ; les images se choisissent dans le répertoire
du scénario, le sélecteur remplacé ; la liste des fichiers créés est celle du scénario (fixture created_files_list).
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
from machincast_metadata.fields import Field, read_directory, read_fields, write_directory, write_fields
from machincast_metadata.queries import write_values
from machincast_metadata.section import MetadataSection
from machincast_metadata.settings import NAME_COLUMN, VALUE_COLUMN, MetadataSettings
from PySide6.QtWidgets import QCheckBox, QComboBox, QFormLayout, QGroupBox
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot
from tests.database_fixtures import configuration_test, sample_database_parameters

from conftest import PLUGIN
from machincast import created_files, plugins
from machincast.clock import FixedClock
from machincast.database import Role, open_connection
from machincast.interface.card import Refusal
from machincast.interface.event_card import EventCard
from machincast.shared import metadata
from machincast.shared.grid_postgres import PostgresGrid

scenarios(str(PLUGIN / "tests" / "features" / "metadata.feature"))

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
	socket, database = sample_database_parameters()
	return open_connection(socket, database, role)


@dataclass
class Context:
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


@pytest.fixture
def test_database(monkeypatch: pytest.MonkeyPatch) -> None:
	"""Les connexions du plugin vont à la base de test, au rôle demandé : jamais à la base de production."""

	def opened(_socket: object, _database: object, role: Role) -> Connection:
		return _connect_as(role)

	monkeypatch.setattr(machincast_metadata, "open_connection", opened)
	monkeypatch.setattr(settings, "open_connection", opened)


def _names(text: str) -> list[str]:
	return re.findall(r"« ([^»]*) »", text)


def _event(connection: Connection, name: str) -> int:
	found = connection.execute("SELECT id FROM events WHERE internal_name = %s", (name,)).fetchone()
	assert found is not None, name
	return int(found[0])


def _properties(connection: Connection, name: str) -> object:
	found = connection.execute("SELECT properties FROM events WHERE internal_name = %s", (name,)).fetchone()
	assert found is not None, name
	return found[0]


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


@given("les événements :")
def events(empty_database: Connection, datatable: list[list[str]]) -> None:
	for name, priority in datatable[1:]:
		empty_database.execute(
			"INSERT INTO events (internal_name, priority, starts_at, ends_at) VALUES (%s, %s, %s, %s)",
			(name.strip(), priority.strip(), "2026-11-23 10:00+01", "2026-11-23 11:00+01"),
		)


@given("les champs :")
def fields_given(empty_database: Connection, datatable: list[list[str]]) -> None:
	found = []
	for name, kind, inherit, value in datatable[1:]:
		found.append(Field(name.strip(), KINDS[kind.strip()], YES[inherit.strip()], value.strip()))
	write_fields(empty_database, found)


@given(parsers.parse("les métadonnées de « {name} » : {values}"))
def values_given(empty_database: Connection, name: str, values: str) -> None:
	write_values(empty_database, _event(empty_database, name), json.loads(values))


@given(parsers.parse("les propriétés de « {name} » : {properties}"))
def properties_given(empty_database: Connection, name: str, properties: str) -> None:
	empty_database.execute("UPDATE events SET properties = %s::jsonb WHERE internal_name = %s", (properties, name))


@given(parsers.parse("le plugin des métadonnées, chargé dans « {executable} »"))
def loaded(test_database: None, executable: str) -> None:
	machincast_metadata.register(_Plugin(executable))  # type: ignore[arg-type]


@given("le répertoire des documents réglé")
def directory_set(empty_database: Connection, context: Context, tmp_path: Path) -> None:
	context.documents = tmp_path / "documents"
	write_directory(empty_database, context.documents)


@given("la liste des fichiers créés par MachinCast")
def listing(monkeypatch: pytest.MonkeyPatch, created_files_list: Path) -> None:
	monkeypatch.setattr(created_files, "LIST", created_files_list)


# ─── Quand ─────────────────────────────────────────────────


@when(parsers.parse("le plugin des métadonnées s'enregistre dans « {executable} »"))
def register(context: Context, executable: str) -> None:
	machincast_metadata.register(_Plugin(executable, context.points))  # type: ignore[arg-type]


@when(parsers.parse("l'encadré « Métadonnées » de « {name} » s'ouvre"))
def open_section(empty_database: Connection, context: Context, qtbot: QtBot, name: str) -> None:
	context.connection = _connect()
	context.section = MetadataSection(context.connection)
	qtbot.addWidget(context.section)
	context.section.changed.connect(lambda: context.changes.append(None))
	identifier = _event(empty_database, name)
	with context.connection.transaction():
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
	assert context.connection is not None
	identifier = _section(context).property("event")
	with context.connection.transaction():
		_section(context).write(int(identifier))


@when("l'encadré s'enregistre")
def write_section(context: Context) -> None:
	_write(context)


@when(parsers.parse("j'ouvre la fiche de l'événement « {name} »"))
def open_card(empty_database: Connection, context: Context, qtbot: QtBot, name: str) -> None:
	context.connection = _connect()
	clock = FixedClock(datetime(2026, 11, 24, 10, tzinfo=ZoneInfo("Europe/Paris")))
	context.card = EventCard(
		context.connection, _event(empty_database, name), clock, repository=PostgresGrid(context.connection, None)
	)
	qtbot.addWidget(context.card)
	context.card.load()
	context.card.show()


def _card(context: Context) -> EventCard:
	assert context.card is not None
	return context.card


@when(parsers.parse("je choisis la priorité « {text} » dans la fiche"))
def choose_priority(context: Context, text: str) -> None:
	box = _card(context).ui.priority
	index = box.findText(text)
	assert index >= 0, text
	box.setCurrentIndex(index)


@when(parsers.re(r"j'ouvre la fenêtre des métadonnées(?P<loaded> du plugin chargé)?$"))
def open_window(empty_database: Connection, context: Context, qtbot: QtBot, loaded: str | None) -> None:
	if loaded is None:
		context.window = MetadataSettings(None, None, _connect)
	else:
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


@when("j'enregistre la fenêtre des métadonnées")
def save_window(context: Context) -> None:
	_window(context).save()


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.re(r"il s'abonne seulement à ?(?P<points>.*)$"))
def subscribed(context: Context, points: str) -> None:
	assert context.points == _names(points)


@then(parsers.parse("les métadonnées de « {name} » sont {expected}"))
def event_metadata(empty_database: Connection, name: str, expected: str) -> None:
	assert metadata.event_metadata(_event(empty_database, name)) == json.loads(expected)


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


@then("la fiche est modifiée")
def modified(context: Context) -> None:
	assert context.changes != []


@then(parsers.parse("les propriétés de « {name} » sont {expected}"))
def properties(empty_database: Connection, name: str, expected: str) -> None:
	assert _properties(empty_database, name) == json.loads(expected)


@then(parsers.parse("l'encadré refuse l'enregistrement : « {message} »"))
def refused(context: Context, message: str) -> None:
	assert context.connection is not None
	with pytest.raises(Refusal) as refusal:
		_write(context)
	assert str(refusal.value) == message


@then(parsers.parse("« {name} » a pour « {field_name} » la copie « {copy} » du répertoire des documents"))
def copied(empty_database: Connection, context: Context, name: str, field_name: str, copy: str) -> None:
	assert context.documents is not None
	identifier = _event(empty_database, name)
	expected = context.documents / copy.replace(f"<{name}>", str(identifier))
	found = _properties(empty_database, name)
	assert isinstance(found, dict)
	assert found["metadata"][field_name] == str(expected)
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


def _card_section(context: Context) -> MetadataSection:
	found = _card(context).findChild(MetadataSection, "metadata")
	assert isinstance(found, MetadataSection)
	return found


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


@then("les champs en base sont :")
def fields_in_database(empty_database: Connection, datatable: list[list[str]]) -> None:
	expected = []
	for name, kind, inherit, value in datatable[1:]:
		expected.append((name.strip(), KINDS[kind.strip()], YES[inherit.strip()], value.strip()))
	found = []
	for stored in read_fields(empty_database):
		found.append((stored.name, stored.kind, stored.inherit, stored.value))
	assert found == expected


@then("le répertoire des documents est en base")
def directory_in_database(empty_database: Connection, context: Context) -> None:
	assert read_directory(empty_database) == context.documents


@then("aucun champ n'est en base")
def no_field(empty_database: Connection) -> None:
	assert read_fields(empty_database) == []


@then(parsers.parse("le champ « {name} » a pour valeur de la radio la copie « {copy} » du répertoire des documents"))
def station_copy(empty_database: Connection, context: Context, name: str, copy: str) -> None:
	assert context.documents is not None
	found = {}
	for stored in read_fields(empty_database):
		found[stored.name] = stored.value
	assert found[name] == str(context.documents / copy)
	assert (context.documents / copy).read_bytes() == PICTURE
