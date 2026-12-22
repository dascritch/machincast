"""Scénarios de l'audit des rotations (https://github.com/dascritch/machincast/issues/433).

Les banques, les sonores, la séquence et les événements sont en base de test. La fenêtre du plugin et la fiche d'une
banque s'ouvrent au rôle machincast_interface, sur la base de test, jamais sur celle de production : la section de la
fiche répond au point « interface.bank_card » des plugins chargés (machincast.plugins.active), que tests/conftest.py
remet à vide après chaque scénario.
"""

import json
import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import datetime
from types import SimpleNamespace
from typing import Any
from zoneinfo import ZoneInfo

import machincast_rotation_audit
import pytest
from machincast_rotation_audit.section import RotationSection
from machincast_rotation_audit.settings import (
	BANK_COLUMN,
	CYCLE_COLUMN,
	INTERVAL_COLUMN,
	STATE_COLUMN,
	TITLES_COLUMN,
	WEEK_COLUMN,
	RotationSettings,
	Row,
)
from machincast_rotation_audit.targets import SCOPE
from machincast_rotation_audit.texts import hours
from PySide6.QtWidgets import QTableWidget
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot
from tests.database_fixtures import configuration_test, sample_database_parameters

from conftest import PLUGIN
from machincast import plugins
from machincast.clock import FixedClock
from machincast.database import Role, open_connection
from machincast.interface.bank_card import BankCard

scenarios(str(PLUGIN / "tests" / "features" / "rotation_audit.feature"))

Connection = Any
PRIORITIES = {"émission": "show", "fil musical": "background_programming"}
FIVE_MINUTES = "300 seconds"


def _connect() -> Connection:
	socket, database = sample_database_parameters()
	return open_connection(socket, database, Role.INTERFACE)


@dataclass
class Context:
	window: RotationSettings | None = None
	card: BankCard | None = None
	connection: Connection | None = None
	points: list[str] = field(default_factory=list)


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
	"""Un plugin chargé, qui note seulement ses abonnements."""

	def __init__(self, executable: str, noted: list[str]) -> None:
		self.context = SimpleNamespace(executable=executable, configuration=configuration_test())
		self.noted = noted

	def on(self, point: str, _function: Any) -> None:
		self.noted.append(point)


def _names(text: str) -> list[str]:
	return re.findall(r"« ([^»]*) »", text)


def _identifier(connection: Connection, table: str, column: str, name: str) -> int:
	found = connection.execute(f"SELECT id FROM {table} WHERE {column} = %s", (name,)).fetchone()
	assert found is not None, name
	return int(found[0])


def _bank(connection: Connection, name: str) -> int:
	return _identifier(connection, "banks", "internal_name", name)


def _window(context: Context) -> RotationSettings:
	assert context.window is not None
	return context.window


def _row(context: Context, name: str) -> Row:
	for row in _window(context).rows:
		if row.rotation.name == name:
			return row
	raise AssertionError(name)


def _item(element: dict[str, Any], name: str) -> dict[str, int]:
	"""L'élément d'une liste, par son nom : une banque, une séquence, ou un sonore par son titre."""
	for table, column, key in element["tables"]:
		found = element["connection"].execute(f"SELECT id FROM {table} WHERE {column} = %s", (name,)).fetchone()
		if found is not None:
			return {key: int(found[0])}
	raise AssertionError(name)


def _create_bank(connection: Connection, name: str, titles: int) -> None:
	bank = connection.execute(
		"INSERT INTO banks (internal_name, mode) VALUES (%s, 'random') RETURNING id", (name,)
	).fetchone()[0]
	for position in range(1, titles + 1):
		sound = connection.execute(
			"INSERT INTO sounds (type, location, title, state, duration) VALUES ('file', %s, %s, 'active', %s)"
			" RETURNING id",
			(f"/sonores/{name}/{position}.mp3", f"{name} {position}", FIVE_MINUTES),
		).fetchone()[0]
		connection.execute(
			"INSERT INTO bank_sounds (bank_id, sound_id, position) VALUES (%s, %s, %s)", (bank, sound, position)
		)


def _target(connection: Connection, name: str, interval: float, margin: float) -> None:
	connection.execute(
		"INSERT INTO parameters (scope, name, public) VALUES (%s, %s, %s::jsonb)",
		(SCOPE, f"bank-{_bank(connection, name)}", json.dumps({"interval": interval, "margin": margin})),
	)


# ─── Étant donné ───────────────────────────────────────────


@given("les banques de titres de 5 minutes :")
def banks_given(empty_database: Connection, datatable: list[list[str]]) -> None:
	for name, titles in datatable[1:]:
		_create_bank(empty_database, name.strip(), int(titles))


@given(parsers.parse("la banque « {name} » de {titles:d} titres de 5 minutes"))
def bank_given(empty_database: Connection, name: str, titles: int) -> None:
	_create_bank(empty_database, name, titles)


@given(parsers.parse("le sonore « {title} » de 5 minutes"))
def sound_given(empty_database: Connection, title: str) -> None:
	empty_database.execute(
		"INSERT INTO sounds (type, location, title, state, duration) VALUES ('file', %s, %s, 'active', %s)",
		(f"/sonores/{title}.mp3", title, FIVE_MINUTES),
	)


@given(parsers.parse("la séquence « {name} », avec {elements}"))
def sequence_given(empty_database: Connection, name: str, elements: str) -> None:
	sequence = empty_database.execute(
		"INSERT INTO sequences (internal_name) VALUES (%s) RETURNING id", (name,)
	).fetchone()[0]
	element = {"connection": empty_database, "tables": [("banks", "internal_name", "bank_id")]}
	for position, part in enumerate(_names(elements), 1):
		found = _item(element, part)
		empty_database.execute(
			"INSERT INTO sequence_items (sequence_id, position, bank_id) VALUES (%s, %s, %s)",
			(sequence, position, found["bank_id"]),
		)


@given(parsers.parse("l'événement « {name} », {priority}, avec la liste {elements}"))
def event_given(empty_database: Connection, name: str, priority: str, elements: str) -> None:
	start = None
	if PRIORITIES[priority] == "show":
		start = "2026-11-23 10:00+01"
	event = empty_database.execute(
		"INSERT INTO events (internal_name, priority, starts_at) VALUES (%s, %s, %s) RETURNING id",
		(name, PRIORITIES[priority], start),
	).fetchone()[0]
	element = {
		"connection": empty_database,
		"tables": [
			("banks", "internal_name", "bank_id"),
			("sequences", "internal_name", "sequence_id"),
			("sounds", "title", "sound_id"),
		],
	}
	for position, part in enumerate(_names(elements), 1):
		found = _item(element, part)
		key = next(iter(found))
		empty_database.execute(
			f"INSERT INTO event_items (event_id, position, {key}) VALUES (%s, %s, %s)",
			(event, position, found[key]),
		)


@given("les rotations visées :")
def targets_given(empty_database: Connection, datatable: list[list[str]]) -> None:
	for name, interval, margin in datatable[1:]:
		_target(empty_database, name.strip(), float(interval), float(margin))


@given(parsers.parse("la rotation visée de « {name} » : toutes les {interval:d} h, à {margin:d} h près"))
def target_given(empty_database: Connection, name: str, interval: int, margin: int) -> None:
	_target(empty_database, name, interval, margin)


@given(parsers.parse("les durées des titres de « {name} » inconnues"))
def unknown_durations(empty_database: Connection, name: str) -> None:
	empty_database.execute(
		"UPDATE sounds SET duration = NULL WHERE id IN (SELECT sound_id FROM bank_sounds WHERE bank_id = %s)",
		(_bank(empty_database, name),),
	)


# ─── Quand ─────────────────────────────────────────────────


@when(parsers.parse("le plugin de l'audit des rotations s'enregistre dans « {executable} »"))
def register(context: Context, executable: str) -> None:
	machincast_rotation_audit.register(_Plugin(executable, context.points))  # type: ignore[arg-type]


@when("la fenêtre de l'audit des rotations s'ouvre")
def open_window(context: Context, qtbot: QtBot) -> None:
	context.window = RotationSettings(None, None, _connect)
	qtbot.addWidget(context.window)
	context.window.show()


@when(parsers.parse("je choisis l'événement « {name} »"))
def choose_event(context: Context, name: str) -> None:
	choice = _window(context).event_choice
	index = choice.findText(name)
	assert index >= 0, name
	choice.setCurrentIndex(index)


@then(parsers.parse("le bouton « Enregistrer » de la fenêtre est {state}"))
def save_state(context: Context, state: str) -> None:
	assert _window(context).save_button.isEnabled() == (state == "disponible")


@when("j'enregistre la fenêtre")
def save_window(context: Context) -> None:
	assert _window(context).save()


@when(parsers.re(r"je surveille « (?P<name>[^»]+) » toutes les (?P<interval>\d+) h, à (?P<margin>\d+) min près"))
def watch(context: Context, name: str, interval: str, margin: str) -> None:
	row = _row(context, name)
	row.watched.setChecked(True)
	row.target.setValue(float(interval))
	row.margin.setValue(int(margin) / 60)


@when(parsers.parse("je ne surveille plus « {name} »"))
def unwatch(context: Context, name: str) -> None:
	_row(context, name).watched.setChecked(False)


@when(parsers.parse("la fiche de la banque « {name} » s'ouvre"))
def open_card(empty_database: Connection, context: Context, qtbot: QtBot, name: str) -> None:
	def section(data: dict[str, Any]) -> RotationSection:
		return RotationSection(data["connection"], data["parent"])

	if context.card is not None:
		context.card.close()
	else:
		plugins.active().points.subscribe("rotation_audit", "interface.bank_card", section)
	if context.connection is None:
		context.connection = _connect()
	clock = FixedClock(datetime(2026, 11, 24, 10, tzinfo=ZoneInfo("Europe/Paris")))
	context.card = BankCard(context.connection, _bank(empty_database, name), clock)
	qtbot.addWidget(context.card)
	context.card.load()
	context.card.show()


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.re(r"il s'abonne seulement à ?(?P<points>.*)$"))
def subscribed(context: Context, points: str) -> None:
	assert context.points == _names(points)


@then(parsers.parse("elle estime les rotations de « {name} »"))
def estimated_event(context: Context, name: str) -> None:
	assert _window(context).event_choice.currentText() == name


def _text(table: QTableWidget, line: int, column: int) -> str:
	item = table.item(line, column)
	assert item is not None
	return item.text()


@then("elle montre les rotations :")
def rotations_shown(context: Context, datatable: list[list[str]]) -> None:
	window = _window(context)
	table = window.table
	shown = []
	for line in range(table.rowCount()):
		row = window.rows[line]
		target = ""
		margin = ""
		if row.watched.isChecked():
			target = hours(row.target.value())
			margin = hours(row.margin.value())
		shown.append(
			[
				_text(table, line, BANK_COLUMN),
				_text(table, line, TITLES_COLUMN),
				_text(table, line, CYCLE_COLUMN),
				_text(table, line, INTERVAL_COLUMN),
				_text(table, line, WEEK_COLUMN),
				target,
				margin,
				_text(table, line, STATE_COLUMN),
			]
		)
	expected = []
	for line in datatable[1:]:
		cells = []
		for cell in line:
			cells.append(cell.strip())
		expected.append(cells)
	assert shown == expected
	assert table.alternatingRowColors()


@then(parsers.parse("l'état de « {name} » est « {state} »"))
def state_shown(context: Context, name: str, state: str) -> None:
	window = _window(context)
	line = window.rows.index(_row(context, name))
	assert _text(window.table, line, STATE_COLUMN) == state


@then(parsers.parse("la rotation visée de « {name} » est en base : {expected}"))
def target_saved(empty_database: Connection, name: str, expected: str) -> None:
	found = empty_database.execute(
		"SELECT public FROM parameters WHERE scope = %s AND name = %s", (SCOPE, f"bank-{_bank(empty_database, name)}")
	).fetchone()
	assert found is not None
	assert found[0] == json.loads(expected)


@then(parsers.parse("« {name} » n'a plus de rotation visée en base"))
def target_removed(empty_database: Connection, name: str) -> None:
	found = empty_database.execute(
		"SELECT 1 FROM parameters WHERE scope = %s AND name = %s", (SCOPE, f"bank-{_bank(empty_database, name)}")
	).fetchone()
	assert found is None


@then(parsers.parse("la fenêtre annonce « {text} »"))
def window_says(context: Context, text: str) -> None:
	assert _window(context).message.text() == text


def _card(context: Context) -> BankCard:
	assert context.card is not None
	return context.card


@then(parsers.parse("la fiche avertit « {text} »"))
def card_warns(context: Context, text: str) -> None:
	card = _card(context)
	assert card.warning.isVisibleTo(card)
	assert card.warning.text() == f"⚠️ {text}"


@then("la fiche n'avertit de rien")
def card_silent(context: Context) -> None:
	card = _card(context)
	assert not card.warning.isVisibleTo(card)
