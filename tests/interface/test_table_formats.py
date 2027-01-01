"""Scénarios des formats de fichier que les plugins ajoutent aux exports de tableau
(https://github.com/dascritch/machincast/issues/391).

Sans base : le tableau est celui d'une fenêtre du scénario, et l'historique lit la doublure de son port. Le plugin des
scénarios, « essai », répond au point « interface.table_formats » des plugins du binaire (machincast.plugins.active).
"""

import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from PySide6.QtGui import QStandardItem, QStandardItemModel
from PySide6.QtWidgets import QDialog, QMainWindow, QTableView, QTabWidget, QVBoxLayout, QWidget
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast import created_files, plugins
from machincast.clock import FixedClock
from machincast.interface import columns, dialogs
from machincast.interface.airplay_tab import AirplayScreen
from machincast.interface.columns import Columns
from machincast.interface.lists import WORDS
from machincast.interface.plays_repository import DisplayedPlay
from machincast.interface.row_hover import RowHover
from machincast.interface.table_formats import TableFormats
from machincast.player.outputs import Line
from machincast.plugins.tables import POINT, Cell, Table, TableFormat
from machincast.shared.colours import EVENT_COLOUR
from tests.airplay_steps import hour
from tests.doubles.plays import InMemoryPlays
from tests.doubles.search import InMemorySearch
from tests.interface_steps import NAME

scenarios("table_formats.feature")

EVENT = 7
"""L'identifiant de l'événement coloré."""


class Coloured(RowHover):
	"""Un délégué qui colore les cellules de ce texte, comme celui des émissions."""

	text = ""
	given = ""

	def colour(self, index: object) -> str | None:
		if index.data() == self.text:  # type: ignore[attr-defined]
			return self.given
		return None


@dataclass
class Export:
	window: QMainWindow
	table: QTableView
	directory: Path
	screen: AirplayScreen | None = None
	filters: list[str] = field(default_factory=list)
	"""Les formats que le sélecteur de fichier a proposés."""
	announced: list[str] = field(default_factory=list)
	received: list[Table] = field(default_factory=list)
	"""Les tableaux que le plugin a reçus."""


def _written(cell: Cell) -> str:
	text = str((cell.value) or (""))
	if cell.colour is not None:
		text += f" {cell.colour}"
	return text


def _in_text(table: Table) -> bytes:
	lines = [" | ".join(table.titles)]
	for row in table.rows:
		lines.append(" | ".join(map(_written, row)))
	return "\n".join([*lines, ""]).encode()


def _answers(answer: object) -> None:
	plugins.active().points.subscribe("essai", POINT, lambda _data: answer)


@given(parsers.parse("un tableau « {name} » d'une fenêtre, avec :"), target_fixture="export")
def table(qtbot: QtBot, tmp_path: Path, name: str, datatable: list[list[str]]) -> Export:
	window = QMainWindow()
	qtbot.addWidget(window)
	TableFormats(lambda point, data: plugins.active().points.collect(point, data), window)
	view = QTableView()
	view.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
	model = QStandardItemModel(0, len(datatable[0]), view)
	model.setHorizontalHeaderLabels(datatable[0])
	for row in datatable[1:]:
		model.appendRow([QStandardItem(text) for text in row])
	view.setModel(model)
	view.setItemDelegate(Coloured(view))
	view.setProperty("columns", Columns(view, name))
	found = Export(window, view, tmp_path)
	window.statusBar().messageChanged.connect(found.announced.append)
	_in_a_tab(found)
	return found


@given(parsers.parse("la couleur « {colour} » pour l'événement « {name} »"))
def colour(export: Export, colour: str, name: str) -> None:
	delegate = export.table.itemDelegate()
	assert isinstance(delegate, Coloured)
	delegate.text, delegate.given = name, colour

	def answer(data: dict[str, object]) -> str | None:
		return {EVENT: colour}.get(data["event"])  # type: ignore[call-overload]

	plugins.active().points.subscribe("palette", EVENT_COLOUR, answer)


@given("le tableau est dans un onglet de la fenêtre")
def _in_a_tab(export: Export) -> None:
	tabs, page = QTabWidget(), QWidget()
	QVBoxLayout(page).addWidget(export.table)
	tabs.addTab(page, "Émissions")
	export.window.setCentralWidget(tabs)


@given("le tableau est dans une fenêtre ouverte par-dessus elle")
def in_a_dialog(export: Export) -> None:
	dialog = QDialog(export.window)
	QVBoxLayout(dialog).addWidget(export.table)


@given(parsers.re(r"un plugin qui offre le format « (?P<label>[^»]+) », d'extension « (?P<extension>[^»]+) »$"))
def offering(export: Export, label: str, extension: str) -> None:
	def write(given: Table) -> bytes:
		export.received.append(given)
		return _in_text(given)

	_answers(TableFormat(label, extension, write))


@given(
	parsers.parse("un plugin qui offre le format « {label} », d'extension « {extension} », et échoue sur « {reason} »")
)
def failing(label: str, extension: str, reason: str) -> None:
	def write(_given: Table) -> bytes:
		raise ValueError(reason)

	_answers(TableFormat(label, extension, write))


@given(parsers.parse("un plugin qui répond « {answer} » à la place d'un format"))
def wrong_answer(answer: str) -> None:
	_answers(answer)


@given(parsers.parse("un fichier « {name} » qui n'est pas de MachinCast"))
def other_file(export: Export, monkeypatch: pytest.MonkeyPatch, name: str) -> None:
	monkeypatch.setattr(created_files, "LIST", export.directory / "fichiers-machincast.txt")
	(export.directory / name).write_text("à moi", encoding="utf-8")


@given(
	parsers.parse("l'historique, avec « {title} » dans « {event} » le {day} à {start}, pendant {seconds:d} secondes")
)
def airplay(export: Export, title: str, event: str, day: str, start: str, seconds: int) -> None:
	begun, lasted = hour(f"{day} {start}"), timedelta(seconds=seconds)
	repository = InMemoryPlays()
	repository.displayed = [
		DisplayedPlay(
			begun, begun + lasted, lasted, None, title, event, None, None, without_incident=True, id_event=EVENT
		)
	]
	hidings = (None, None, None, None)
	repository.exported = [
		Line(
			begun, begun + lasted, lasted, True, None, title, None, event, (None, None, None, None), None, None, hidings
		)
	]
	screen = AirplayScreen(
		repository, InMemorySearch(WORDS), FixedClock(begun + timedelta(hours=1)), parent=export.window
	)
	export.window.setCentralWidget(screen)
	screen.refresh()
	export.screen = screen


def _choose(export: Export, name: str, format_: str | None) -> Callable[..., tuple[Path, str]]:
	"""Le sélecteur de fichier : il note les formats proposés, et rend celui du scénario, ou le premier."""

	def choose(_parent: QWidget, _offers: str, filters: list[str], _title: str = "") -> tuple[Path, str]:
		export.filters = filters
		return export.directory / name, (format_) or (filters[0])

	return choose


@when(
	parsers.re(
		r"j'exporte ce tableau sous « (?P<name>[^»]+) », dans le (?:premier format|format « (?P<format_>[^»]+) »)$"
	)
)
def export_table(export: Export, monkeypatch: pytest.MonkeyPatch, name: str, format_: str | None) -> None:
	monkeypatch.setattr(columns, "choose_file", _choose(export, name, format_))
	export.table.property("columns").export()


@when(parsers.parse("j'exporte l'historique sous « {name} », dans le format « {format_} »"))
def export_airplay(export: Export, monkeypatch: pytest.MonkeyPatch, name: str, format_: str) -> None:
	monkeypatch.setattr(dialogs, "choose_export", _choose(export, name, format_))
	assert export.screen is not None
	export.screen.export.click()


@then(parsers.parse("les formats proposés sont {formats}"))
def offered(export: Export, formats: str) -> None:
	assert export.filters == NAME.findall(formats)


@then(parsers.parse("le fichier « {name} » contient :"))
def content(export: Export, name: str, docstring: str) -> None:
	assert (export.directory / name).read_text(encoding="utf-8-sig") == f"{docstring}\n"


@then(parsers.parse("le fichier « {name} » n'existe pas"))
def absent(export: Export, name: str) -> None:
	assert not (export.directory / name).exists()


@then(parsers.parse("le fichier « {name} » n'a pas changé"))
def unchanged(export: Export, name: str) -> None:
	assert (export.directory / name).read_text(encoding="utf-8") == "à moi"


@then(parsers.parse("la fenêtre annonce « Tableau exporté dans » et le chemin de « {name} »"))
def exported(export: Export, name: str) -> None:
	assert export.window.statusBar().currentMessage() == f"Tableau exporté dans {export.directory / name}."


@then(parsers.parse("la fenêtre annonce « Export impossible : {reason} »"))
def impossible(export: Export, reason: str) -> None:
	assert export.window.statusBar().currentMessage() == f"Export impossible : {reason}"


@then("la fenêtre annonce un export impossible")
def refused(export: Export) -> None:
	assert export.window.statusBar().currentMessage().startswith("Export impossible : ")


@then(parsers.re(r"le journal dit « (?P<text>.+) »$"))
def logged(caplog: pytest.LogCaptureFixture, text: str) -> None:
	assert text in [record.getMessage() for record in caplog.records if record.levelno >= logging.WARNING]


@then(parsers.parse("le plugin a reçu le tableau « {name} », de {count:d} colonnes, dont :"))
def received(export: Export, name: str, count: int, datatable: list[list[str]]) -> None:
	(given,) = export.received
	assert (given.name, len(given.titles)) == (name, count)
	(row,) = given.rows
	for title, expected in datatable[1:]:
		cell = row[given.titles.index(title)]
		shown = _shown(cell)
		assert shown == expected, title


def _shown(cell: Cell) -> str:
	text = str(cell.value)
	if isinstance(cell.value, datetime):
		text = f"{cell.value.astimezone():%Y-%m-%d %H:%M:%S}"
	if cell.colour is not None:
		text += f", couleur {cell.colour}"
	return text
