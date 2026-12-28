"""Scénarios de l'écran des incidents sur la doublure de son port
(https://github.com/dascritch/machincast/issues/1159)."""

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta

import pytest
from PySide6.QtCore import QPoint
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.interface import incidents
from machincast.interface.incidents import IncidentScreen
from machincast.interface.incidents_repository import LogEntry
from tests.doubles.incidents import InMemoryIncidents
from tests.interface_steps import NAME, type_

scenarios("incident_screen.feature")

FOLLOW = 20
"""Millisecondes entre deux relectures de l'écran affiché, dans ces scénarios."""


@pytest.fixture(autouse=True)
def fast(monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setattr(incidents, "FOLLOW", FOLLOW)


@pytest.fixture
def repository() -> InMemoryIncidents:
	return InMemoryIncidents()


@dataclass
class Place:
	"""La ligne choisie, et la première à l'écran, par leur message."""

	chosen: str
	first: str


def _place(screen: IncidentScreen) -> Place:
	(chosen,) = screen.table.selectionModel().selectedRows(3)
	first = screen.table.indexAt(QPoint(1, 1)).siblingAtColumn(3)
	return Place(str(chosen.data()), str(first.data()))


def _kinds(screen: IncidentScreen) -> list[str]:
	model = screen.table.model()
	return [str(model.index(row, 2).data()) for row in range(model.rowCount())]


def _note(repository: InMemoryIncidents, moment: datetime, level: str, kind: str, message: str = "") -> None:
	repository.log.append(LogEntry(len(repository.log), moment.astimezone(), level, kind, message))


# ─── Étant donné ───────────────────────────────────────────


@given("le log en mémoire :")
def log(repository: InMemoryIncidents, datatable: list[list[str]]) -> None:
	for row in datatable[1:]:
		moment, level, kind, message = [cell.strip() for cell in row]
		_note(repository, datetime.fromisoformat(moment), level, kind, message)


@given("le log en mémoire est vide")
def empty_log(repository: InMemoryIncidents) -> None:
	repository.log.clear()


@given(parsers.parse("{count:d} alertes « {kind} » dans le log en mémoire, une par minute depuis « {start} »"))
def warnings(repository: InMemoryIncidents, count: int, kind: str, start: str) -> None:
	for rank in range(count):
		_note(repository, datetime.fromisoformat(start) + timedelta(minutes=rank), "warning", kind, f"n° {rank}")


# ─── Quand ─────────────────────────────────────────────────


@when("l'écran des incidents s'affiche", target_fixture="screen")
def shown(repository: InMemoryIncidents, qtbot: QtBot) -> IncidentScreen:
	screen = IncidentScreen(repository)
	qtbot.addWidget(screen)
	screen.resize(900, 400)
	screen.show()
	screen.refresh()
	return screen


@when(parsers.parse("Machin player note l'incident « {kind} » à « {timestamp} »"))
def incident(repository: InMemoryIncidents, kind: str, timestamp: str) -> None:
	_note(repository, datetime.fromisoformat(timestamp), "incident", kind)


@when(parsers.parse("Machin player note l'information « {kind} » à « {timestamp} »"))
def information(repository: InMemoryIncidents, kind: str, timestamp: str) -> None:
	_note(repository, datetime.fromisoformat(timestamp), "info", kind)


@when(parsers.re(r"je (?P<gesture>coche|décoche) « Montrer aussi les informations »"))
def show_information(screen: IncidentScreen, gesture: str) -> None:
	assert screen.ui.information.isChecked() == (gesture == "décoche")
	screen.ui.information.click()


@when(parsers.parse("je tape « {text} » dans le filtre des incidents"))
def apply_filter(screen: IncidentScreen, qtbot: QtBot, text: str) -> None:
	type_(qtbot, screen.ui.filter_, text)


@when("je descends dans la liste des incidents, et j'y choisis une ligne", target_fixture="before")
def scrolled(screen: IncidentScreen, qtbot: QtBot) -> Place:
	table = screen.table
	qtbot.waitUntil(lambda: table.verticalScrollBar().maximum() > 0)
	table.scrollTo(table.model().index(40, 0), table.ScrollHint.PositionAtTop)
	table.selectRow(42)
	before = _place(screen)
	assert before.first != table.model().index(0, 3).data()
	return before


@when("la base ne répond plus à l'écran des incidents")
def unreachable(repository: InMemoryIncidents, qtbot: QtBot, caplog: pytest.LogCaptureFixture) -> None:
	caplog.clear()
	repository.error = "connexion perdue"
	asked = repository.readings
	qtbot.waitUntil(lambda: repository.readings >= asked + 3)


@when("l'écran des incidents se relit")
def refreshed(screen: IncidentScreen) -> None:
	screen.refresh()


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.re(r"la liste des incidents montre (?:bientôt )?les natures (?P<kinds>.+)"))
def shows(screen: IncidentScreen, qtbot: QtBot, kinds: str) -> None:
	qtbot.waitUntil(lambda: _kinds(screen) == NAME.findall(kinds))


@then(parsers.re(r"la liste des incidents commence (?:bientôt )?par la nature « (?P<kind>[^»]+) »"))
def starts_with(screen: IncidentScreen, qtbot: QtBot, kind: str) -> None:
	qtbot.waitUntil(lambda: _kinds(screen)[0] == kind)


@then("la même ligne est choisie, et les mêmes lignes sont à l'écran")
def same_place(screen: IncidentScreen, before: Place) -> None:
	assert _place(screen) == before


@then(parsers.parse("le compte des incidents est « {text} »"))
def count(screen: IncidentScreen, text: str) -> None:
	assert screen.ui.count.text() == text


def _errors(caplog: pytest.LogCaptureFixture) -> list[str]:
	return [record.message for record in caplog.records if record.levelno >= logging.ERROR]


@then("le journal n'a aucune erreur")
def no_error(caplog: pytest.LogCaptureFixture) -> None:
	assert _errors(caplog) == []


@then(parsers.parse("le journal a l'erreur « {text} »"))
def has_error(caplog: pytest.LogCaptureFixture, text: str) -> None:
	assert text in _errors(caplog)
