"""Scénarios du style du bureau KDE et du survol des lignes (https://github.com/dascritch/machincast/issues/728)."""

import json
import logging
import os
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

import pytest
from PySide6.QtCore import QEvent, QPoint, QPointF, QRect, qVersion
from PySide6.QtGui import QCursor, QEnterEvent, QImage, QStandardItem, QStandardItemModel
from PySide6.QtWidgets import (
	QAbstractItemView,
	QApplication,
	QGroupBox,
	QLabel,
	QProxyStyle,
	QStyle,
	QStyleOptionComplex,
	QStyleOptionViewItem,
	QTableView,
	QVBoxLayout,
	QWidget,
)
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.interface import desktop_style, expandable
from machincast.interface.columns import Columns
from machincast.interface.default_screen import EventStripe

scenarios("desktop_style.feature")


@dataclass
class System:
	libraries: Path
	found: Path | None = None
	journal: list[str] = field(default_factory=list)
	paths: list[str] = field(default_factory=list)


def _system(directory: Path, version: str) -> System:
	"""Les bibliothèques d'un système, au Qt de cette version, ou sans Qt."""
	if version != "absent":
		(directory / "qt6" / "plugins").mkdir(parents=True)
		(directory / f"libQt6Core.so.{version}").touch()
		(directory / "libQt6Core.so.6").symlink_to(f"libQt6Core.so.{version}")
	return System(directory)


@given(parsers.parse("un système au Qt « {version} »"), target_fixture="system")
def system(tmp_path: Path, version: str) -> System:
	return _system(tmp_path, version)


@given("un système au Qt de l'interface", target_fixture="system")
def same_system(tmp_path: Path) -> System:
	return _system(tmp_path, qVersion())


@when(
	parsers.re(r"l'interface, au Qt « (?P<version>[^»]+) », cherche les greffons du bureau « ?(?P<desktop>[^»]*?) ?»")
)
def look_for(system: System, caplog: pytest.LogCaptureFixture, version: str, desktop: str) -> None:
	with caplog.at_level(logging.INFO, logger=desktop_style.__name__):
		system.found = desktop_style.plugins(desktop, system.libraries, version)
	system.journal = caplog.messages


@then("elle prend les greffons du système")
def taken(system: System) -> None:
	assert (system.found, system.journal) == (system.libraries / "qt6" / "plugins", [])


@then("elle garde les siens")
def kept(system: System) -> None:
	assert (system.found, system.journal) == (None, [])


@then(parsers.parse("elle garde les siens, et le journal dit « {text} »"))
def kept_and_said(system: System, text: str) -> None:
	assert (system.found, system.journal) == (None, [text])


CREATION = """
import json, sys
from pathlib import Path
from PySide6.QtCore import QCoreApplication
from machincast.interface import desktop_style
from machincast.interface.application import application
desktop_style.LIBRARIES = Path(sys.argv[1])
application("essai")
print(json.dumps(QCoreApplication.libraryPaths()))
"""


@when("l'application de l'interface se crée sous KDE, dans un autre processus")
def created(system: System) -> None:
	environment = {**os.environ, "XDG_CURRENT_DESKTOP": "KDE", "QT_QPA_PLATFORM": "offscreen"}
	done = subprocess.run(
		[sys.executable, "-c", CREATION, str(system.libraries)],
		env=environment,
		capture_output=True,
		text=True,
		check=True,
	)
	system.paths = json.loads(done.stdout)


@then("les greffons du système y viennent après ceux de PySide6")
def after(system: System) -> None:
	rank = system.paths.index(str(system.libraries / "qt6" / "plugins"))
	(own,) = [path for path in system.paths if "PySide6" in path]
	assert system.paths.index(own) < rank, system.paths


# ─── Survol ────────────────────────────────────────────────


def _table(qtbot: QtBot, behaviour: QAbstractItemView.SelectionBehavior) -> QTableView:
	table = QTableView()
	qtbot.addWidget(table)
	model = QStandardItemModel(table)
	for row in range(3):
		model.appendRow([QStandardItem(f"{row}, {column}") for column in range(4)])
	table.setModel(model)
	table.setSelectionBehavior(behaviour)
	table.resize(600, 200)
	table.show()
	return table


@given(parsers.parse("un tableau de 3 lignes et 4 colonnes, qui se choisit par {choice}"), target_fixture="table")
def table(qtbot: QtBot, choice: str) -> QTableView:
	behaviours = {
		"lignes": QAbstractItemView.SelectionBehavior.SelectRows,
		"cellules": QAbstractItemView.SelectionBehavior.SelectItems,
	}
	shown = _table(qtbot, behaviours[choice])
	Columns(shown, "essai")
	return shown


@given("un tableau de 3 lignes et 4 colonnes, au trait de couleur des événements", target_fixture="table")
def striped(qtbot: QtBot) -> QTableView:
	shown = _table(qtbot, QAbstractItemView.SelectionBehavior.SelectRows)
	shown.setItemDelegate(EventStripe(shown))
	Columns(shown, "essai")
	return shown


@when(parsers.parse("la souris survole la cellule {column:d} de la ligne {row:d}"))
def hover(table: QTableView, column: int, row: int) -> None:
	position = table.visualRect(table.model().index(row, column)).center()
	_move(table, position)


@when("la souris quitte le tableau")
def leave(table: QTableView) -> None:
	QCursor.setPos(table.mapToGlobal(QPoint(-50, -50)))
	QApplication.sendEvent(table.viewport(), QEvent(QEvent.Type.Leave))


def _move(table: QTableView, position: QPoint) -> None:
	glob = table.viewport().mapToGlobal(position)
	QCursor.setPos(glob)
	entry = QEnterEvent(QPointF(position), QPointF(position), QPointF(glob))
	QApplication.sendEvent(table.viewport(), entry)


def _hovered(table: QTableView) -> list[tuple[int, int]]:
	"""Les cellules que leur délégué dit survolées, en plus de celle que Qt survole."""
	found = []
	model = table.model()
	for row in range(model.rowCount()):
		for column in range(model.columnCount()):
			option = QStyleOptionViewItem()
			option.initFrom(table)
			option.state &= ~QStyle.StateFlag.State_MouseOver
			table.itemDelegate().initStyleOption(option, model.index(row, column))
			if option.state & QStyle.StateFlag.State_MouseOver:
				found.append((row, column))
	return found


@then(parsers.parse("les cellules survolées sont toutes celles de la ligne {row:d}"))
def whole_row(table: QTableView, row: int) -> None:
	assert _hovered(table) == [(row, column) for column in range(4)]


@then(parsers.parse("les cellules survolées sont la cellule {column:d} de la ligne {row:d}"))
def only_cell(table: QTableView, column: int, row: int) -> None:
	"""Qt seul la teinte : le délégué n'ajoute rien."""
	assert _hovered(table) == []
	assert table.indexAt(table.viewport().mapFromGlobal(QCursor.pos())) == table.model().index(row, column)


@then("aucune cellule n'est survolée")
def none_hovered(table: QTableView) -> None:
	assert _hovered(table) == []


# ─── Zones dépliables ──────────────────────────────────────


class Centred(QProxyStyle):
	"""Les titres des encarts où Breeze les place : au centre."""

	def subControlRect(
		self,
		control: QStyle.ComplexControl,
		option: QStyleOptionComplex,
		sub_control: QStyle.SubControl,
		widget: QWidget | None = None,
	) -> QRect:
		found = super().subControlRect(control, option, sub_control, widget)
		if sub_control == QStyle.SubControl.SC_GroupBoxLabel:
			found.moveCenter(QPoint(option.rect.center().x(), found.center().y()))
		return found


@pytest.fixture
def style() -> QStyle | None:
	return None


@given("un style qui centre les titres des encarts, comme celui de KDE", target_fixture="style")
def centred() -> QStyle:
	return Centred("Fusion")


@given(parsers.parse("une zone dépliable « {title} », {state}"), target_fixture="group")
def expandable_group(qtbot: QtBot, style: QStyle | None, title: str, state: str) -> QGroupBox:
	group = QGroupBox(title)
	qtbot.addWidget(group)
	if style is not None:
		group.setStyle(style)
	arrangement = QVBoxLayout(group)
	arrangement.addWidget(QLabel(""))
	expandable.make_expandable(group, expanded=state == "dépliée")
	group.resize(500, 120)
	return group


def _inked(image: QImage, height: int) -> tuple[int, int]:
	"""La première et la dernière colonne où un texte se dessine, dans cette hauteur, bords du cadre à part."""
	dark = []
	for x in range(3, image.width() - 3):
		lightness = [image.pixelColor(x, y).lightness() for y in range(4, height)]
		if min(lightness) < 110:
			dark.append(x)
	return dark[0], dark[-1]


@then("son titre se dessine à gauche, dans la police des autres textes")
def title_left(group: QGroupBox) -> None:
	metrics = group.fontMetrics()
	first, last = _inked(group.grab().toImage(), metrics.height())
	assert first < expandable.TITLE_LEFT + metrics.averageCharWidth()
	assert abs((last - first) - metrics.horizontalAdvance(group.title())) <= metrics.averageCharWidth()


@then("son titre est celui que dessine le style")
def title_untouched(group: QGroupBox) -> None:
	plain = QGroupBox(group.title())
	plain.resize(group.size())
	assert group.grab().toImage() == plain.grab().toImage()
