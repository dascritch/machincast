"""Scénarios des textes et des contrôles lisibles (https://github.com/dascritch/machincast/issues/978).

Le tour des écrans se fait dans un processus par langue (tests.legibility) : machincast la fixe à son import.
"""

import os
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import psycopg
import pytest
from PySide6.QtCore import QLocale, QPoint, QPointF, QRect, QRectF, Qt
from PySide6.QtGui import QColor, QFontInfo, QFontMetricsF
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
	QApplication,
	QBoxLayout,
	QComboBox,
	QDoubleSpinBox,
	QHBoxLayout,
	QLabel,
	QLineEdit,
	QPushButton,
	QSizePolicy,
	QTableWidget,
	QVBoxLayout,
	QWidget,
)
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.interface import block_label, scrolling, table_height
from machincast.interface.calendar import COLOURS, FADE, name_colour
from machincast.interface.default_screen import LIT_LIGHT, OFF_LIGHT, light_style
from machincast.interface.display import NUMBERS
from machincast.interface.plugins_page import Offered, PluginWindow
from machincast.shared.colours import contrast, mixed
from tests import legibility, screenshots
from tests.interface_steps import NAME
from tests.waiting import quiet

scenarios("legibility.feature")

Connection = psycopg.Connection[tuple[object, ...]]
TEXT = "Une explication assez longue pour passer à la ligne plusieurs fois dans une fenêtre étroite. " * 3
READABLE = 4.5
"""Le contraste que demande WCAG 2.2 à un texte."""


# ─── Le tour des écrans ────────────────────────────────────


@when(
	parsers.parse(
		"je fais le tour des écrans de l'interface en « {code} », avec la police du poste, puis agrandie d'un tiers"
	),
	target_fixture="found",
)
def tour(empty_database: Connection, tmp_path: Path, code: str) -> str:
	found = tmp_path / "coupes.txt"
	completed = subprocess.run(
		[sys.executable, "-m", "tests.legibility", str(found)],
		cwd=screenshots.ROOT,
		env={**os.environ, screenshots.LANGUAGE_VARIABLE: code},
		capture_output=True,
		text=True,
		check=False,
	)
	assert completed.returncode == 0, completed.stderr[-3000:]
	return found.read_text(encoding="utf-8")


@then("aucun texte ni contrôle n'y est coupé")
def nothing_cut(found: str) -> None:
	assert found == "", f"\n{found}"


def _explanation() -> QWidget:
	label = QLabel(TEXT)
	label.setWordWrap(True)
	label.setFixedSize(300, label.heightForWidth(300))
	return label


def _choice() -> QWidget:
	combo = QComboBox()
	combo.addItem("Un choix au texte assez long")
	return combo


def _field() -> QWidget:
	field = QLineEdit()
	field.setPlaceholderText("Une indication")
	return field


def _number() -> QWidget:
	spin = QDoubleSpinBox()
	spin.setLocale(NUMBERS)
	spin.setValue(1.5)
	return spin


ELEMENTS: dict[str, Callable[[], QWidget]] = {
	"explication": _explanation,
	"bouton": lambda: QPushButton("Un bouton"),
	"choix": _choice,
	"champ": _field,
	"tableau": lambda: QTableWidget(2, 2),
	"nombre": _number,
}
FAULTS: dict[str, tuple[str, Callable[[QWidget], None]]] = {
	"une explication dont une ligne manque": (
		"explication",
		lambda widget: widget.setFixedHeight(widget.height() - widget.fontMetrics().height()),
	),
	"un bouton plus étroit que son texte": ("bouton", lambda widget: widget.setFixedWidth(30)),
	"un choix plus étroit que son texte": ("choix", lambda widget: widget.setFixedWidth(60)),
	"une indication plus longue que le champ": ("champ", lambda widget: widget.setFixedWidth(40)),
	"un tableau réduit à ses titres": ("tableau", lambda widget: widget.setFixedHeight(20)),
	"un nombre écrit à l'anglaise": ("nombre", lambda widget: widget.setLocale(QLocale("en"))),
}


@given("une fenêtre où tous ces éléments ont leur taille", target_fixture="shown")
def sound_window(qtbot: QtBot) -> QWidget:
	return _window(qtbot, None)


@given(parsers.parse("une fenêtre avec {fault}"), target_fixture="shown")
def faulty_window(qtbot: QtBot, fault: str) -> QWidget:
	return _window(qtbot, FAULTS[fault])


def _window(qtbot: QtBot, fault: tuple[str, Callable[[QWidget], None]] | None) -> QWidget:
	window = QWidget()
	qtbot.addWidget(window)
	arrangement = QVBoxLayout(window)
	for name, build in ELEMENTS.items():
		widget = build()
		widget.setObjectName(name)
		if (fault is not None) and (fault[0] == name):
			fault[1](widget)
		arrangement.addWidget(widget)
	window.show()
	return window


@then(parsers.parse("le tour des écrans y trouve « {element} »"))
def fault_found(shown: QWidget, element: str) -> None:
	found = legibility.cut(shown)
	assert len(found) == 1, found
	assert found[0].startswith(f"{element} : "), found


@then("le tour des écrans n'y trouve rien")
def nothing_found(shown: QWidget) -> None:
	assert legibility.cut(shown) == []


# ─── Un écran plus grand que sa fenêtre ────────────────────


class Page(QWidget):
	"""Une page de réglages, telle qu'une préférence ou une fiche."""

	def __init__(self) -> None:
		super().__init__()
		self.arrangement = QVBoxLayout(self)
		self.choice = QComboBox()
		self.choice.addItems(["premier", "deuxième", "troisième"])
		self.choice.setCurrentIndex(1)
		self.explanation = QLabel(TEXT)
		self.explanation.setWordWrap(True)
		self.table = QTableWidget(20, 2)
		self.row = QHBoxLayout()
		self.boxes: list[QWidget] = []


@given("une page de réglages qui défile, avec un tableau et une longue explication", target_fixture="page")
def tall_page(qtbot: QtBot) -> Page:
	page = Page()
	qtbot.addWidget(page)
	for widget in (page.choice, page.explanation, page.table):
		page.arrangement.addWidget(widget)
	scrolling.Scrolling(page)
	scrolling.prepare(page)
	return page


@given(
	parsers.parse("une page de réglages qui défile, avec deux encarts de {width:d} pixels sur une ligne"),
	target_fixture="page",
)
def page_of_boxes(qtbot: QtBot, width: int) -> Page:
	page = Page()
	qtbot.addWidget(page)
	for _index in range(2):
		box = QPushButton()
		box.setMinimumWidth(width)
		box.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
		page.boxes.append(box)
		page.row.addWidget(box)
	page.arrangement.addLayout(page.row)
	scrolling.Scrolling(page)
	return page


@given(parsers.parse("une page de réglages qui défile, avec deux colonnes de {width:d} pixels"), target_fixture="page")
def page_of_columns(qtbot: QtBot, width: int) -> Page:
	"""Des colonnes vides : seul le trait se dessine sur la page."""
	page = Page()
	qtbot.addWidget(page)
	page.arrangement.addLayout(page.row)
	for _index in range(2):
		box = QWidget()
		box.setMinimumSize(width, 100)
		page.boxes.append(box)
		column = QVBoxLayout()
		column.addWidget(box)
		page.row.addLayout(column)
	scrolling.separate(page.row)
	scrolling.Scrolling(page)
	return page


@when(parsers.re(r"la première colonne est (?P<state>montrée|cachée)"))
def first_column(page: Page, state: str) -> None:
	page.boxes[0].setVisible(state == "montrée")
	QApplication.processEvents()


def _drawn_places(page: Page) -> QRect:
	"""Ce qui se dessine sur la page, dans son fond."""
	image = _scrolling(page).content.grab().toImage()
	background = image.pixel(0, 0)
	found = QRect()
	for x in range(image.width()):
		for y in range(image.height()):
			if image.pixel(x, y) != background:
				found |= QRect(x, y, 1, 1)
	return found


@then("un trait vertical, de leur hauteur, est entre ses colonnes")
def line_between(page: Page) -> None:
	left, right = (column.geometry() for column in page.boxes)
	line = _drawn_places(page)
	assert left.right() < line.left() <= line.right() < right.left()
	assert abs((line.left() - left.right()) - (right.left() - line.right())) <= 1
	assert line.width() <= 2
	assert (line.top(), line.bottom()) == (left.top(), left.bottom())


@then("ses colonnes ont l'espacement du style")
def style_spacing(page: Page) -> None:
	columns = page.row.findChildren(QVBoxLayout)
	assert [column.spacing() for column in columns] == [page.arrangement.spacing()] * 2


@then("Qt n'a signalé aucun dessin hors de propos")
def painted_in_order(qtlog: Any) -> None:
	assert [record.message for record in qtlog.records if "aint" in record.message] == []


@then("la page n'a aucun trait")
def no_line(page: Page) -> None:
	assert _drawn_places(page).isNull()


@given(parsers.parse("sa fenêtre fait {width:d} × {height:d} pixels"))
@when(parsers.parse("sa fenêtre fait {width:d} × {height:d} pixels"))
def window_size(qtbot: QtBot, page: Page, width: int, height: int) -> None:
	page.resize(width, height)
	page.show()
	qtbot.waitUntil(lambda: page.size().toTuple() == (width, height))
	QApplication.processEvents()


@when(parsers.parse("le premier encart en demande {width:d}"))
def wider_box(page: Page, width: int) -> None:
	page.boxes[0].setMinimumWidth(width)


def _scrolling(window: QWidget) -> scrolling.Scrolling:
	found = window.findChild(scrolling.Scrolling)
	assert isinstance(found, scrolling.Scrolling)
	return found


@given(
	parsers.re(
		r"une fiche qui défile au-dessus de ses boutons, avec les champs (?P<names>«.+), et le bouton « (?P<end>.+) »$"
	),
	target_fixture="page",
)
def card(qtbot: QtBot, names: str, end: str) -> Page:
	"""Construite comme un écran compilé : ses champs, puis ses boutons, enfants de la fiche."""
	page = Page()
	qtbot.addWidget(page)
	for name in NAME.findall(names):
		field = QLineEdit(page)
		field.setObjectName(name)
		page.arrangement.addWidget(field)
	foot = QHBoxLayout()
	button = QPushButton(page)
	button.setObjectName(end)
	foot.addWidget(button)
	page.arrangement.addLayout(foot)
	scrolling.Scrolling(page).leave_foot()
	page.show()
	return page


@then(parsers.re(r"Tab passe par (?P<names>«.+)"))
def tab_order(page: Page, names: str) -> None:
	found = []
	widget = page.nextInFocusChain()
	while widget is not page:
		if (widget is not None) and (widget.focusPolicy() & Qt.FocusPolicy.TabFocus):
			found.append(widget.objectName())
		assert widget is not None
		widget = widget.nextInFocusChain()
	assert found == NAME.findall(names)


@when(parsers.re(r"je tourne la molette sur son choix(?P<focus>, qui a le focus)?$"))
def turn_wheel(qtbot: QtBot, page: Page, focus: str | None) -> None:
	page.choice.clearFocus()
	if focus is not None:
		page.activateWindow()
		page.choice.setFocus()
		qtbot.waitUntil(page.choice.hasFocus)
	handle = page.windowHandle()
	assert handle is not None
	# Par la fenêtre, comme une vraie molette : un événement envoyé au widget lui-même ne passerait pas à son parent.
	centre = QPointF(page.choice.mapTo(page, page.choice.rect().center()))
	QTest.wheelEvent(handle, centre, QPoint(0, -120))
	QApplication.processEvents()


@then("la page défile en hauteur")
def scrolls(page: Page) -> None:
	assert _scrolling(page).verticalScrollBar().maximum() > 0
	assert _scrolling(page).horizontalScrollBar().maximum() == 0


@then(parsers.parse("son explication est entière, et son tableau a au moins {lines:d} lignes"))
def whole(page: Page, lines: int) -> None:
	assert page.explanation.height() >= page.explanation.heightForWidth(page.explanation.width())
	assert page.table.viewport().height() >= lines * table_height.row_height(page.table)


@then(parsers.re(r"ses encarts sont (?P<place>côte à côte|l'un sous l'autre)"))
def placed(qtbot: QtBot, page: Page, place: str) -> None:
	expected = {
		"côte à côte": QBoxLayout.Direction.LeftToRight,
		"l'un sous l'autre": QBoxLayout.Direction.TopToBottom,
	}[place]
	qtbot.waitUntil(lambda: page.row.direction() == expected)
	qtbot.waitUntil(lambda: (page.boxes[0].y() == page.boxes[1].y()) is (place == "côte à côte"))


@then("son choix n'a pas changé, et la page a défilé")
def only_scrolled(page: Page) -> None:
	assert page.choice.currentIndex() == 1
	assert _scrolling(page).verticalScrollBar().value() > 0


@then("son choix a changé")
def changed(page: Page) -> None:
	assert page.choice.currentIndex() == 2
	assert _scrolling(page).verticalScrollBar().value() == 0


@given(
	parsers.parse("la fenêtre d'un plugin, qui cache un formulaire de {width:d} × {height:d} pixels"),
	target_fixture="plugin_window",
)
def plugin_window(qtbot: QtBot, width: int, height: int) -> PluginWindow:
	window = PluginWindow(Offered("essai", "Essai", "1.0.0", "Un plugin d'essai", ()))
	qtbot.addWidget(window)
	form = QWidget()
	form.setObjectName("formulaire")
	form.setMinimumSize(width, height)
	form.hide()
	_scrolling(window).arrangement.addWidget(form)
	window.show()
	return window


@when("le plugin montre son formulaire")
def form_shown(plugin_window: PluginWindow) -> None:
	form = plugin_window.findChild(QWidget, "formulaire")
	assert isinstance(form, QWidget)
	form.show()


@when("le bureau rend aussitôt à la fenêtre sa taille d'avant")
def given_back(qtbot: QtBot, plugin_window: PluginWindow) -> None:
	before = plugin_window.size()
	qtbot.waitUntil(lambda: plugin_window.height() > 400)
	plugin_window.resize(before)


@when(parsers.parse("je réduis la fenêtre du plugin à {height:d} pixels de haut"))
def reduced(qtbot: QtBot, plugin_window: PluginWindow, height: int) -> None:
	quiet(qtbot, 2 * scrolling.SETTLING, reason="le bureau a fini de placer la fenêtre")
	plugin_window.resize(plugin_window.width(), height)


@then(parsers.parse("la fenêtre du plugin garde {height:d} pixels de haut"))
def kept(qtbot: QtBot, plugin_window: PluginWindow, height: int) -> None:
	quiet(qtbot, 2 * scrolling.SETTLING, reason="la fenêtre ne grandit plus")
	assert plugin_window.height() == height


@then("sa fenêtre le montre entier, sans défiler")
def form_whole(qtbot: QtBot, plugin_window: PluginWindow) -> None:
	bars = (_scrolling(plugin_window).horizontalScrollBar(), _scrolling(plugin_window).verticalScrollBar())
	qtbot.waitUntil(lambda: plugin_window.height() > 400)
	qtbot.waitUntil(lambda: [bar.maximum() for bar in bars] == [0, 0])


# ─── Calendrier ────────────────────────────────────────────


def _label(qapp: QApplication, name: str, width: int, height: int) -> block_label.Label:
	font = qapp.font()
	font.setPixelSize(12)
	return block_label.fitted(name, QRectF(0, 0, width, height), font)


@then(parsers.parse("un bloc de {width:d} × {height:d} pixels montre « {name} » en « {shown} », à {size:d} pixels"))
def block_shows(qapp: QApplication, width: int, height: int, name: str, shown: str, size: int) -> None:
	label = _label(qapp, name, width, height)
	assert QFontInfo(label.font).pixelSize() == size
	text = label.text
	assert QFontMetricsF(label.font).horizontalAdvance(text) <= width
	if shown.endswith("…"):
		# Le nombre de lettres gardées dépend de la police du poste.
		assert (text.endswith("…")) and (name.startswith(text.removesuffix("…").rstrip())), text
	else:
		assert text == shown


@then(parsers.parse("un bloc de {width:d} × {height:d} pixels ne montre rien de « {name} »"))
def block_without_name(qapp: QApplication, width: int, height: int, name: str) -> None:
	assert _label(qapp, name, width, height).text == ""


@then(
	parsers.parse(
		"un bloc de {width:d} × {height:d} pixels ne montre que la première ligne de « {first} » et « {second} »"
	)
)
def first_line_only(qapp: QApplication, width: int, height: int, first: str, second: str) -> None:
	assert _label(qapp, f"{first}\n{second}", width, height).text == first


@then(parsers.parse("sur le fond « {background} », le nom des blocs de chaque priorité a un contraste d'au moins 4,5"))
def names_readable(background: str) -> None:
	for priority, colour in COLOURS.items():
		on_air = name_colour(colour, QColor(background), on_air=True).name()
		faded = name_colour(colour, QColor(background), on_air=False).name()
		assert contrast(on_air, colour.name()) >= READABLE, priority
		assert contrast(faded, mixed(colour.name(), FADE / 255, background)) >= READABLE, priority


# ─── Voyants ───────────────────────────────────────────────


@then(parsers.parse("allumé en « {tint} », le texte du voyant « {name} » a un contraste d'au moins 4,5"))
def lit_light(tint: str, name: str) -> None:
	style = light_style(LIT_LIGHT, tint, 9.0)
	assert f"background: {tint}" in style, name
	colour = style.split("; color: ")[1].split(";")[0]
	assert contrast(colour, tint) >= READABLE, name


@then("éteint, il a la couleur des textes de l'écran")
def off_light() -> None:
	assert "color" not in light_style(OFF_LIGHT, "#d03030", 9.0)


@then("sa taille suit celle de la police de l'écran")
def light_size() -> None:
	assert "font-size: 8.0pt" in light_style(OFF_LIGHT, "#d03030", 10.0)
	assert "font-size: 9.6pt" in light_style(LIT_LIGHT, "#d03030", 12.0)


@pytest.fixture(autouse=True)
def fusion(qapp: QApplication) -> None:
	"""Les mesures du tour des écrans valent pour le style des captures."""
	qapp.setStyle("Fusion")


# ─── Fenêtres refermées ────────────────────────────────────

CLOSED_WINDOWS = """
import gc
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QDialog
from machincast.interface import scrolling

application = QApplication([])
lost = []
application.primaryScreen().destroyed.connect(lambda: lost.append(1), Qt.ConnectionType.DirectConnection)

def open_and_close():
	window = QDialog()
	window.itself = window
	window.resize(scrolling.wanted_size(window))
	window.show()
	window.close()

for _round in range(5):
	open_and_close()
	open_and_close()
	gc.collect()
assert not lost, "écran détruit"
QDialog().show()
"""
"""Dans son propre processus : un écran détruit ferait planter toute la suite. Comme les fenêtres de l'interface, que
gardent leurs propres fonctions, celles-ci se citent elles-mêmes : seul le ramasse-miettes les efface."""


@when(
	"des fenêtres s'ouvrent à la taille de leur contenu, puis se referment, dans une application à part",
	target_fixture="closed_windows",
)
def closed_windows() -> subprocess.CompletedProcess[str]:
	return subprocess.run(
		[sys.executable, "-c", CLOSED_WINDOWS],
		cwd=screenshots.ROOT,
		capture_output=True,
		text=True,
		timeout=60,
		check=False,
	)


@then("l'écran du poste existe toujours, et une autre fenêtre s'ouvre")
def screen_kept(closed_windows: subprocess.CompletedProcess[str]) -> None:
	assert closed_windows.returncode == 0, closed_windows.stderr[-1500:]
