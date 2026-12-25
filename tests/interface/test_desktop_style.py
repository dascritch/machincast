"""Scénarios du style du bureau KDE et du survol des lignes (https://github.com/dascritch/machincast/issues/728)."""

import json
import logging
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from xml.etree import ElementTree

import pytest
from PySide6.QtCore import QEvent, QPoint, QPointF, QRect, Qt, qVersion
from PySide6.QtGui import (
	QCursor,
	QEnterEvent,
	QFont,
	QFontMetrics,
	QImage,
	QPainter,
	QPalette,
	QStandardItem,
	QStandardItemModel,
)
from PySide6.QtWidgets import (
	QAbstractItemView,
	QApplication,
	QCheckBox,
	QDoubleSpinBox,
	QFormLayout,
	QGroupBox,
	QHBoxLayout,
	QLabel,
	QLineEdit,
	QListWidget,
	QProxyStyle,
	QPushButton,
	QStyle,
	QStyleHintReturn,
	QStyleOption,
	QStyleOptionTab,
	QStyleOptionViewItem,
	QTableView,
	QVBoxLayout,
	QWidget,
)
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.interface import desktop_style, expandable, forms, sections
from machincast.interface.columns import Columns
from machincast.interface.default_screen import EventStripe
from machincast.interface.tab_widget import TabWidget

scenarios("desktop_style.feature")

NAME = re.compile(r"« ([^»]+) »")
SCREENS = Path(desktop_style.__file__).parent / "ui"


@dataclass
class System:
	libraries: Path
	found: list[str] = field(default_factory=list)
	journal: list[str] = field(default_factory=list)
	paths: list[str] = field(default_factory=list)


def _system(directory: Path, version: str) -> System:
	"""Les bibliothèques d'un système, au Qt de cette version, ou sans Qt."""
	if version != "absent":
		(directory / "qt6" / "plugins").mkdir(parents=True)
		(directory / f"libQt6Core.so.{version}").touch()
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
	assert (system.found, system.journal) == ([str(system.libraries / "qt6" / "plugins")], [])


@then("elle garde les siens")
def kept(system: System) -> None:
	assert (system.found, system.journal) == ([], [])


@then(parsers.parse("elle garde les siens, et le journal dit « {text} »"))
def kept_and_said(system: System, text: str) -> None:
	assert (system.found, system.journal) == ([], [text])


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


# ─── Blocs titrés ──────────────────────────────────────────


@given(parsers.parse("un bloc « {title} », {state}"), target_fixture="group")
def section(qtbot: QtBot, title: str, state: str) -> QGroupBox:
	screen = QWidget()
	group = QGroupBox(title, screen)
	arrangement = QVBoxLayout(group)
	arrangement.addWidget(QLabel(""))
	if state != "non dépliable":
		expandable.make_expandable(group, "essai/encarts", expanded=state == "déplié")
	forms.align(screen)
	group.setParent(None)
	qtbot.addWidget(group)
	group.resize(500, 120)
	# Le lissage sous-pixel, réglage du poste, ne se dessine que sur un fond opaque : le bloc capturé et l'image
	# attendue n'auraient pas les mêmes pixels (https://github.com/dascritch/machincast/issues/1023).
	font = group.font()
	font.setStyleStrategy(QFont.StyleStrategy.NoSubpixelAntialias)
	group.setFont(font)
	return group


def _drawn(group: QGroupBox) -> QImage:
	return group.grab().toImage()


def _title(group: QGroupBox) -> range:
	"""Les colonnes du texte du titre."""
	left = sections.title_left(group)
	return range(left, left + sections.title_width(group))


def _marked(image: QImage, column: int, rows: range) -> bool:
	"""Dans ces lignes, la colonne n'est pas que du fond."""
	background = image.pixel(0, image.height() - 1)
	return any(image.pixel(column, row) != background for row in rows)


def _written(group: QGroupBox, left: int, text: str, *, bold: bool) -> bool:
	"""Ce texte se dessine à cette place dans la ligne du titre, en gras ou en maigre, à la taille des autres textes."""
	font = QFont(group.font())
	font.setBold(bold)
	expected = QImage(group.size(), QImage.Format.Format_RGB32)
	expected.fill(group.palette().window().color())
	with QPainter(expected) as painter:
		painter.setPen(group.palette().color(QPalette.ColorRole.WindowText))
		painter.setFont(font)
		painter.drawText(left, sections.TITLE_MARGIN // 2 + group.fontMetrics().ascent(), text)
	place = QRect(left, 0, QFontMetrics(font).horizontalAdvance(text), group.fontMetrics().height())
	return _drawn(group).convertToFormat(QImage.Format.Format_RGB32).copy(place) == expected.copy(place)


@then("son titre se dessine à gauche, en gras, à la taille des autres textes")
def title_left(group: QGroupBox) -> None:
	left = sections.title_left(group)
	assert left <= sections.ARROW + 2 * sections.LINE_GAP
	assert _written(group, left, group.title(), bold=True)


@when(parsers.parse("son résumé est « {summary} »"))
def summarized(group: QGroupBox, summary: str) -> None:
	expandable.summarize(group, summary)


@then(parsers.parse("« {title} » se dessine en gras, puis « {summary} » en maigre"))
def two_weights(group: QGroupBox, title: str, summary: str) -> None:
	assert _written(group, _title(group).start, title, bold=True)
	assert _written(group, _title(group).stop, f" {summary}", bold=False)


@then("un trait va de son résumé à son bord droit")
def line_after_summary(group: QGroupBox) -> None:
	image, metrics = _drawn(group), group.fontMetrics()
	start = _title(group).stop + metrics.horizontalAdvance(sections.shown_end(group)) + sections.LINE_GAP
	assert all(_marked(image, column, range(metrics.height())) for column in range(start, image.width()))


@then("un trait va de son titre à son bord droit")
def line_to_edge(group: QGroupBox) -> None:
	image, height = _drawn(group), group.fontMetrics().height()
	columns = range(_title(group).stop + sections.LINE_GAP, image.width())
	assert all(_marked(image, column, range(height)) for column in columns)


ARROWS = {
	"vers le bas": QStyle.PrimitiveElement.PE_IndicatorArrowDown,
	"vers la droite": QStyle.PrimitiveElement.PE_IndicatorArrowRight,
}


@then(parsers.parse("la flèche du style, {direction}, est devant son titre"))
def style_arrow(group: QGroupBox, direction: str) -> None:
	place = QRect(sections.TITLE_LEFT, 0, sections.ARROW, sections.title_height(group))
	expected = QImage(group.size(), QImage.Format.Format_RGB32)
	expected.fill(group.palette().window().color())
	option = QStyleOption()
	option.initFrom(group)
	option.rect = place
	with QPainter(expected) as painter:
		group.style().drawPrimitive(ARROWS[direction], option, painter, group)
	assert _drawn(group).convertToFormat(QImage.Format.Format_RGB32).copy(place) == expected.copy(place)
	assert place.right() < _title(group).start


@then("il n'a pas de cadre")
def frameless(group: QGroupBox) -> None:
	image = _drawn(group)
	below = range(sections.title_height(group), image.height())
	for column in (0, image.width() // 2, image.width() - 1):
		assert not _marked(image, column, below)


@when("son résumé est plus long que lui", target_fixture="narrowest")
def long_summary(group: QGroupBox) -> int:
	"""La largeur minimale du bloc, avant son résumé."""
	before = group.minimumSizeHint().width()
	expandable.summarize(group, "crossfade " * 50)
	return before


@then("sa largeur minimale ne change pas")
def same_width(group: QGroupBox, narrowest: int) -> None:
	assert group.minimumSizeHint().width() == narrowest


@then("son résumé finit par « … », dans sa largeur")
def elided_summary(group: QGroupBox) -> None:
	shown = sections.shown_end(group)
	assert shown.strip().startswith(": crossfade")
	assert shown.endswith("…")
	assert _title(group).stop + group.fontMetrics().horizontalAdvance(shown) <= group.width()


@when("la touche Tab donne le focus au bloc", target_fixture="titles")
def focused_group(group: QGroupBox, qtbot: QtBot) -> tuple[QImage, QImage]:
	"""Le titre du bloc, avant et après."""
	window, field = QWidget(), QLineEdit()
	qtbot.addWidget(window)
	arrangement = QVBoxLayout(window)
	arrangement.addWidget(field)
	arrangement.addWidget(group)
	window.show()
	window.activateWindow()
	field.setFocus()
	qtbot.waitUntil(field.hasFocus)
	title = QRect(0, 0, _title(group).stop, group.height())
	before = _drawn(group).copy(title)
	qtbot.keyClick(field, Qt.Key.Key_Tab)
	assert group.hasFocus()
	after = _drawn(group).copy(title)
	# La fenêtre s'efface à la fin de l'étape, sans le bloc.
	group.setParent(None)
	return before, after


@then("son titre est souligné")
def title_underlined(titles: tuple[QImage, QImage]) -> None:
	before, after = titles
	assert before != after


# ─── Onglets ───────────────────────────────────────────────


@given(parsers.re(r"une fenêtre aux onglets (?P<names>«.+»)$"), target_fixture="tabs")
def tabs(qtbot: QtBot, names: str) -> TabWidget:
	shown = TabWidget()
	qtbot.addWidget(shown)
	for name in NAME.findall(names):
		shown.addTab(QWidget(), name)
	return shown


@when(parsers.re(r"sa barre d'onglets reçoit le focus (?P<origin>.+)"))
def focused(tabs: TabWidget, qtbot: QtBot, origin: str) -> None:
	tabs.show()
	tabs.activateWindow()
	qtbot.waitUntil(tabs.tabBar().hasFocus, timeout=2000)
	reasons = {
		"par la touche Tab": Qt.FocusReason.TabFocusReason,
		"d'un onglet qui se ferme": Qt.FocusReason.OtherFocusReason,
	}
	if origin in reasons:
		tabs.tabBar().clearFocus()
		tabs.tabBar().setFocus(reasons[origin])


@then(parsers.re(r"son onglet ouvert (?P<shown>montre|ne montre pas) le focus"))
def tab_focus(tabs: TabWidget, shown: str) -> None:
	option = QStyleOptionTab()
	bar = tabs.tabBar()
	assert bar.hasFocus()
	bar.initStyleOption(option, tabs.currentIndex())
	assert bool(option.state & QStyle.StateFlag.State_HasFocus) is (shown == "montre")


# ─── Formulaires ───────────────────────────────────────────


class RightLabels(QProxyStyle):
	"""Les intitulés des formulaires où Breeze les cale : à droite."""

	def styleHint(
		self,
		hint: QStyle.StyleHint,
		option: QStyleOption | None = None,
		widget: QWidget | None = None,
		returned: QStyleHintReturn | None = None,
	) -> int:
		if hint == QStyle.StyleHint.SH_FormLayoutLabelAlignment:
			return int(Qt.AlignmentFlag.AlignRight)
		return super().styleHint(hint, option, widget, returned)


def _field(kind: str) -> QWidget | QHBoxLayout:
	if kind == "un nombre":
		field = QDoubleSpinBox()
		field.setFixedHeight(38)
		return field
	if kind == "une liste de plusieurs lignes":
		return QListWidget()
	line = QHBoxLayout()
	line.addWidget(QLabel("Fil musical"), 1)
	button = QPushButton()
	button.setFixedHeight(38)
	line.addWidget(button)
	return line


def _form(qtbot: QtBot, rows: list[tuple[QWidget, QWidget | QHBoxLayout]], style: QStyle | None = None) -> QWidget:
	screen = QWidget()
	qtbot.addWidget(screen)
	if style is not None:
		screen.setStyle(style)
	form = QFormLayout(screen)
	for label, beside in rows:
		form.addRow(label, beside)  # type: ignore[arg-type]
	forms.align(screen)
	screen.resize(500, 400)
	screen.show()
	return screen


@given(
	parsers.re(r"un formulaire dont (?P<label>un texte|une case à cocher) précède (?P<beside>.+)"),
	target_fixture="screen",
)
def one_row(qtbot: QtBot, label: str, beside: str) -> QWidget:
	labels = {"un texte": QLabel, "une case à cocher": QCheckBox}
	return _form(qtbot, [(labels[label]("Événement"), _field(beside))])


@given("un style qui cale les intitulés à droite, comme celui de KDE", target_fixture="style")
def right_labels() -> QStyle:
	return RightLabels("Fusion")


@given(parsers.re(r"un formulaire aux cases (?P<names>«.+»)$"), target_fixture="screen")
def ticked_form(qtbot: QtBot, style: QStyle, names: str) -> QWidget:
	return _form(qtbot, [(QCheckBox(name), QDoubleSpinBox()) for name in NAME.findall(names)], style)


def _place(screen: QWidget, row: int, role: QFormLayout.ItemRole) -> QRect:
	form = screen.layout()
	assert isinstance(form, QFormLayout)
	return form.itemAt(row, role).geometry()


def _centres(screen: QWidget) -> tuple[int, int]:
	label = _place(screen, 0, QFormLayout.ItemRole.LabelRole)
	beside = _place(screen, 0, QFormLayout.ItemRole.FieldRole)
	return label.center().y(), beside.center().y()


@then("l'intitulé est à la hauteur du champ")
def level(screen: QWidget) -> None:
	label, beside = _centres(screen)
	assert abs(label - beside) <= 1


@then("l'intitulé est en haut du champ")
def on_top(screen: QWidget) -> None:
	label, beside = _centres(screen)
	assert label < beside / 2


@then("ses cases commencent à la même place")
def same_start(screen: QWidget) -> None:
	starts = [_place(screen, row, QFormLayout.ItemRole.LabelRole).left() for row in (0, 1)]
	assert starts[0] == starts[1], starts


@then("aucun écran .ui n'a de champ sur toute la largeur derrière un intitulé")
def no_wide_field() -> None:
	forms_seen = 0
	wide = []
	for screen in sorted(SCREENS.glob("*.ui")):
		for form in ElementTree.parse(screen).iterfind(".//layout[@class='QFormLayout']"):
			forms_seen += 1
			labelled = {item.get("row") for item in form.iterfind("item[@column='0']")}
			for item in form.iterfind("item[@column='1'][@colspan='2']"):
				if item.get("row") in labelled:
					wide.append(f"{screen.name} : {item[0].get('name')}")
	assert forms_seen >= 10
	assert wide == []
