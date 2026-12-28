"""Scénarios de l'écran des incidents (https://github.com/dascritch/machincast/issues/35).

Les étapes de la fenêtre, des listes et des fiches sont dans tests/interface_steps.py ; celles-ci écrivent le log de
la base de test, comme Machin player, et lisent l'écran.
"""

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta

import psycopg
import pytest
from PySide6.QtCore import QModelIndex, QPoint, Qt
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.interface import incidents
from machincast.interface.incidents import IncidentScreen
from tests.interface_steps import NAME, Connection, Context, identifier, type_, window
from tests.waiting import quiet

scenarios("incidents.feature")

FOLLOW = 20
"""Millisecondes entre deux relectures de l'onglet affiché, dans les scénarios."""


@pytest.fixture(autouse=True)
def fast(monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setattr(incidents, "FOLLOW", FOLLOW)


@dataclass
class Place:
	"""La ligne choisie, et la première à l'écran, par leur message."""

	chosen: str
	first: str


def place(interface: Context) -> Place:
	table = screen(interface).table
	(chosen,) = table.selectionModel().selectedRows(3)
	first = table.indexAt(QPoint(1, 1)).siblingAtColumn(3)
	return Place(str(chosen.data()), str(first.data()))


def screen(interface: Context) -> IncidentScreen:
	opened = window(interface).ui.tabs.currentWidget()
	assert isinstance(opened, IncidentScreen), opened
	return opened


def lines(interface: Context) -> list[dict[str, str]]:
	model = screen(interface).table.model()
	titles = []
	for column in range(model.columnCount()):
		titles.append(str(model.headerData(column, Qt.Orientation.Horizontal)))
	lines = []
	for row in range(model.rowCount()):
		column_dict = {}
		for column, title in enumerate(titles):
			column_dict[title] = str((model.index(row, column).data()) or (""))
		lines.append(column_dict)
	return lines


def note(database: Connection, timestamp: str, level: str, kind: str, message: str, references: dict[str, str]) -> None:
	"""Une entrée du log, comme l'écrit Machin player ; chaque référence par le nom de l'élément."""
	ids = {
		"sound": ("sounds", "title"),
		"bank": ("banks", "internal_name"),
		"event": ("events", "internal_name"),
	}
	values = {}
	for identifier_key in ids:
		values[identifier_key] = None
	for key, (table, column) in ids.items():
		if references.get(key, "") != "":
			values[key] = identifier(database, table, column, references[key])
	database.execute(
		"INSERT INTO log (logged_at, level, kind, message, sound_id, bank_id, event_id)"
		" VALUES (%s, %s, %s, %s, %s, %s, %s)",
		(
			datetime.fromisoformat(timestamp).astimezone(),
			level,
			kind,
			message,
			values["sound"],
			values["bank"],
			values["event"],
		),
	)


# ─── Étant donné ───────────────────────────────────────────


@given("le log :")
def log(empty_database: Connection, datatable: list[list[str]]) -> None:
	headers, *rows = datatable
	for values in rows:
		header_list = []
		for header in headers:
			header_list.append(header.strip())
		cells = []
		for v in values:
			cells.append(v.strip())
		line = dict(zip(header_list, cells, strict=True))
		note(empty_database, line["logged_at"], line["level"], line["kind"], line["message"], line)


@given("le log est vide")
def empty_log(empty_database: Connection) -> None:
	empty_database.execute("DELETE FROM log")


@given(parsers.parse("{count:d} alertes « {kind} » dans le log, une par minute depuis « {start} »"))
def warnings(empty_database: Connection, count: int, kind: str, start: str) -> None:
	departure = datetime.fromisoformat(start)
	for rank in range(count):
		note(empty_database, (departure + timedelta(minutes=rank)).isoformat(), "warning", kind, f"n° {rank}", {})


# ─── Quand ─────────────────────────────────────────────────


@when(parsers.parse("Machin player note l'incident « {kind} » à « {timestamp} »"))
def incident(empty_database: Connection, kind: str, timestamp: str) -> None:
	note(empty_database, timestamp, "incident", kind, "", {})


@when(parsers.parse("Machin player note l'information « {kind} » à « {timestamp} »"))
def note_information(empty_database: Connection, kind: str, timestamp: str) -> None:
	note(empty_database, timestamp, "info", kind, "", {})


@when("je descends dans la liste des incidents, et j'y choisis une ligne", target_fixture="before")
def scrolled(interface: Context, qtbot: QtBot) -> Place:
	table = screen(interface).table
	qtbot.waitUntil(lambda: table.verticalScrollBar().maximum() > 0)
	table.scrollTo(table.model().index(40, 0), table.ScrollHint.PositionAtTop)
	table.selectRow(42)
	before = place(interface)
	assert before.first != lines(interface)[0]["Message"]
	return before


@when("la base ne répond plus à l'écran des incidents")
def unreachable(
	interface: Context, qtbot: QtBot, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
	calls: list[int] = []

	def lost(_connection: Connection, limit: int, *, information: bool) -> None:
		calls.append(limit)
		raise psycopg.OperationalError("the connection is lost")

	caplog.clear()
	monkeypatch.setattr(incidents.queries, "log_lines", lost)
	qtbot.waitUntil(lambda: len(calls) >= 3)


@when(parsers.re(r"je (?P<gesture>coche|décoche) « Montrer aussi les informations »"))
def information(interface: Context, gesture: str) -> None:
	box = screen(interface).ui.information
	assert box.isChecked() == (gesture == "décoche")
	box.click()


@when(parsers.parse("je tape « {text} » dans le filtre des incidents"))
def apply_filter(interface: Context, qtbot: QtBot, text: str) -> None:
	type_(qtbot, screen(interface).ui.filter_, text)


@when(parsers.parse("j'ouvre la cellule « {cell} » de l'entrée « {kind} »"))
def open_cell(interface: Context, qtbot: QtBot, cell: str, kind: str) -> None:
	table = screen(interface).table
	model = table.model()
	found_list = []
	for row in range(model.rowCount()):
		for column in range(model.columnCount()):
			if (model.index(row, 2).data() == kind) and (model.index(row, column).data() == cell):
				found_list.append(model.index(row, column))
	assert len(found_list) == 1, found_list
	index: QModelIndex = found_list[0]
	table.scrollTo(index)
	centre = table.visualRect(index).center()
	qtbot.mouseClick(table.viewport(), Qt.MouseButton.LeftButton, pos=centre)
	qtbot.mouseDClick(table.viewport(), Qt.MouseButton.LeftButton, pos=centre)


# ─── Alors ─────────────────────────────────────────────────


@then("la liste des incidents montre :")
def shows(interface: Context, datatable: list[list[str]]) -> None:
	headers, *rows = datatable
	expected_list = []
	for values in rows:
		keys = []
		for header in headers:
			keys.append(header.strip())
		cells = []
		for v in values:
			cells.append(v.strip())
		expected_list.append(dict(zip(keys, cells, strict=True)))
	assert lines(interface) == expected_list


@then(parsers.re(r"la liste des incidents montre bientôt les natures (?P<kinds>.+)"))
def soon(interface: Context, qtbot: QtBot, kinds: str) -> None:
	qtbot.waitUntil(lambda: [line["Nature"] for line in lines(interface)] == NAME.findall(kinds))


@then(parsers.parse("la liste des incidents commence bientôt par la nature « {kind} »"))
def first_soon(interface: Context, qtbot: QtBot, kind: str) -> None:
	qtbot.waitUntil(lambda: lines(interface)[0]["Nature"] == kind)


@then("la même ligne est choisie, et les mêmes lignes sont à l'écran")
def same_place(interface: Context, before: Place) -> None:
	assert place(interface) == before


@then(parsers.parse("l'onglet des incidents, caché, garde {count:d} entrées"))
def hidden(interface: Context, qtbot: QtBot, count: int) -> None:
	quiet(qtbot, FOLLOW * 10, reason="l'onglet caché ne se relit pas")
	assert window(interface).incidents.model.rowCount() == count


@then("le journal n'a aucune erreur")
def no_error(caplog: pytest.LogCaptureFixture) -> None:
	assert [record.message for record in caplog.records if record.levelno >= logging.ERROR] == []


@then(parsers.re(r"la liste des incidents montre les natures (?P<kinds>.+)"))
def kinds(interface: Context, kinds: str) -> None:
	line_list = []
	for line in lines(interface):
		line_list.append(line["Nature"])
	assert line_list == NAME.findall(kinds)


@then(parsers.parse("la liste des incidents commence par la nature « {kind} »"))
def first(interface: Context, kind: str) -> None:
	assert lines(interface)[0]["Nature"] == kind


@then(parsers.parse("le compte des incidents est « {text} »"))
def count(interface: Context, text: str) -> None:
	assert screen(interface).ui.count.text() == text
