"""Scénarios de la hauteur des tableaux (https://github.com/dascritch/machincast/issues/1032)."""

from collections.abc import Callable
from dataclasses import dataclass, field

from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
	QAbstractItemView,
	QApplication,
	QComboBox,
	QLabel,
	QListWidget,
	QTableWidget,
	QTreeWidget,
	QTreeWidgetItem,
	QVBoxLayout,
	QWidget,
)
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.interface import scrolling, table_height
from machincast.interface.table_height import Handle

scenarios("table_height.feature")

LEFT = Qt.MouseButton.LeftButton
NOTHING = Qt.KeyboardModifier.NoModifier


def _table(rows: int) -> QAbstractItemView:
	return QTableWidget(rows, 2)


def _tree(rows: int) -> QAbstractItemView:
	tree = QTreeWidget()
	tree.addTopLevelItems([QTreeWidgetItem([f"Ligne {row}"]) for row in range(rows)])
	return tree


def _list(rows: int) -> QAbstractItemView:
	list_ = QListWidget()
	list_.addItems([f"Ligne {row}" for row in range(rows)])
	return list_


VIEWS: dict[str, Callable[[int], QAbstractItemView]] = {"un tableau": _table, "un arbre": _tree, "une liste": _list}


@dataclass
class Opened:
	"""La page ouverte ; before, la hauteur de son tableau et ce dont elle défile, avant un geste."""

	kind: str
	rows: int
	page: QWidget = field(init=False)
	view: QAbstractItemView = field(init=False)
	before: tuple[int, int] = (0, 0)

	def build(self, qtbot: QtBot) -> None:
		self.page = QWidget()
		qtbot.addWidget(self.page)
		arrangement = QVBoxLayout(self.page)
		self.view = VIEWS[self.kind](self.rows)
		self.view.setObjectName("essai")
		arrangement.addWidget(QLabel("Avant"))
		arrangement.addWidget(self.view)
		arrangement.addWidget(QLabel("Après"))
		scrolling.Scrolling(self.page)
		scrolling.prepare(self.page)

	def measures(self) -> tuple[int, int]:
		area = self.page.findChild(scrolling.Scrolling)
		assert isinstance(area, scrolling.Scrolling)
		return self.view.height(), area.verticalScrollBar().maximum()

	def handle(self) -> Handle:
		found = self.page.findChild(Handle)
		assert isinstance(found, Handle)
		return found


# ─── Étant donné ───────────────────────────────────────────


@given(
	parsers.re(
		r"une page qui défile, avec (?P<kind>un tableau|un arbre|une liste) de (?P<rows>\d+) lignes, entre deux explications"
	),
	target_fixture="opened",
)
def page(qtbot: QtBot, kind: str, rows: str) -> Opened:
	opened = Opened(kind, int(rows))
	opened.build(qtbot)
	return opened


@given("une page qui défile, avec un champ qui suggère des noms", target_fixture="suggesting")
def suggesting_page(qtbot: QtBot) -> QWidget:
	shown = QWidget()
	qtbot.addWidget(shown)
	choice = QComboBox()
	choice.setEditable(True)
	choice.addItems(["Café Noir", "Les Pavés"])
	completer = choice.completer()
	assert completer is not None
	# Sa liste existe dès qu'elle est demandée.
	completer.popup()
	QVBoxLayout(shown).addWidget(choice)
	scrolling.Scrolling(shown)
	scrolling.prepare(shown)
	return shown


@given(parsers.parse("sa liste est limitée à {height:d} pixels de haut"))
def limited(opened: Opened, height: int) -> None:
	opened.view.setMaximumHeight(height)


@given(parsers.parse("sa fenêtre fait {width:d} × {height:d} pixels"))
@when(parsers.parse("sa fenêtre fait {width:d} × {height:d} pixels"))
def size(opened: Opened, width: int, height: int) -> None:
	opened.page.resize(width, height)
	opened.page.show()
	QTest.qWait(50)
	opened.before = opened.measures()


# ─── Quand ─────────────────────────────────────────────────


@when("la police de son tableau double")
def bigger_font(opened: Opened) -> None:
	font = opened.view.font()
	font.setPointSizeF(font.pointSizeF() * 2)
	opened.view.setFont(font)
	QTest.qWait(50)


def _mouse(handle: Handle, kind: QEvent.Type, place: QPoint, pressed: Qt.MouseButton) -> None:
	event = QMouseEvent(kind, QPointF(handle.mapFromGlobal(place)), QPointF(place), LEFT, pressed, NOTHING)
	QApplication.sendEvent(handle, event)


@when(parsers.re(r"je tire la poignée de (?P<pixels>\d+) pixels vers le (?P<way>bas|haut)"))
def drag(opened: Opened, pixels: str, way: str) -> None:
	handle = opened.handle()
	start = handle.mapToGlobal(handle.rect().center())
	end = start + QPoint(0, int(pixels) * {"bas": 1, "haut": -1}[way])
	_mouse(handle, QEvent.Type.MouseButtonPress, start, LEFT)
	_mouse(handle, QEvent.Type.MouseMove, end, LEFT)
	_mouse(handle, QEvent.Type.MouseButtonRelease, end, Qt.MouseButton.NoButton)
	QTest.qWait(50)


@when("je double-clique sur la poignée")
def double_click(opened: Opened) -> None:
	QTest.mouseDClick(opened.handle(), LEFT)
	QTest.qWait(50)


@when("la même page s'ouvre de nouveau")
def reopen(qtbot: QtBot, opened: Opened) -> None:
	opened.page.close()
	size_before, before = opened.page.size(), opened.before
	opened.build(qtbot)
	size(opened, size_before.width(), size_before.height())
	opened.before = before


@when("la page cache son tableau")
def hide(opened: Opened) -> None:
	opened.view.hide()
	QTest.qWait(50)


# ─── Alors ─────────────────────────────────────────────────


@then("son tableau montre au moins 5 lignes, sans compter ses titres ni sa barre de défilement")
def five_lines(opened: Opened) -> None:
	assert opened.view.viewport().height() >= 5 * table_height.row_height(opened.view)


@then(parsers.parse("une poignée est sous son tableau, avec l'infobulle « {text} »"))
def handle_under(opened: Opened, text: str) -> None:
	handle = opened.handle()
	assert handle.isVisible()
	assert handle.toolTip() == text
	assert handle.cursor().shape() == Qt.CursorShape.SplitVCursor
	place, table = handle.geometry(), opened.view.geometry()
	assert (place.left(), place.width()) == (table.left(), table.width())
	assert place.top() > table.bottom()


@then(parsers.parse("son tableau a {pixels:d} pixels de plus"))
def taller(opened: Opened, pixels: int) -> None:
	assert opened.view.height() == opened.before[0] + pixels


@then(parsers.parse("la page défile en hauteur, de {pixels:d} pixels de plus"))
def scrolls_more(opened: Opened, pixels: int) -> None:
	assert opened.measures()[1] == opened.before[1] + pixels


@then("son tableau a retrouvé sa hauteur")
def as_before(opened: Opened) -> None:
	assert opened.measures() == opened.before


@then("elle n'a aucune poignée")
def without_handle(suggesting: QWidget) -> None:
	assert suggesting.findChildren(Handle) == []


@then("aucune poignée n'est montrée")
def no_handle(opened: Opened) -> None:
	assert not opened.handle().isVisible()
