"""Les textes et les contrôles coupés de l'interface (https://github.com/dascritch/machincast/issues/978).

« python -m tests.legibility FICHIER », lancé par legibility.feature, ouvre chaque écran sur la démonstration des
captures (tests.screenshots), dans la base de test, avec tous les plugins : les onglets et les fiches de la fenêtre
principale, dans chaque taille de SIZES, et les autres fenêtres à leur ouverture, sur l'écran SCREEN. Il le fait avec chaque police
de FONTS, et écrit dans le fichier ce que cut() y trouve, une ligne par défaut. MACHINCAST_SCREENSHOTS_LANGUAGE donne
la langue, comme pour les captures.

cut() mesure, sans lire de pixels, chaque élément visible d'une fenêtre : sa place, et ce que demande son texte. Un
élément qu'une zone défilante cache n'est pas coupé : il se lit en défilant.
"""

import functools
import json
import os
import re
import sys
import tempfile
from collections.abc import Callable, Iterator
from datetime import timedelta
from pathlib import Path

from PySide6.QtCore import QCoreApplication, QEvent, Qt
from PySide6.QtGui import QTextDocument
from PySide6.QtWidgets import (
	QAbstractItemView,
	QAbstractSpinBox,
	QApplication,
	QCheckBox,
	QComboBox,
	QDoubleSpinBox,
	QFormLayout,
	QGroupBox,
	QHeaderView,
	QLabel,
	QLayoutItem,
	QLineEdit,
	QPushButton,
	QRadioButton,
	QScrollArea,
	QStyle,
	QStyleOptionComboBox,
	QTabBar,
	QTabWidget,
	QToolButton,
	QWidget,
)

from machincast.audio import Device
from machincast.clock import FixedClock
from machincast.configuration import Crossfades
from machincast.configuration import load as load_configuration
from machincast.database import url_yoyo
from machincast.interface import expandable, public_title, scrolling, sections, sound_criteria, table_height
from machincast.interface.accounts_postgres import PostgresAccounts
from machincast.interface.api_tab import ApiUserDialog
from machincast.interface.calendar import Title
from machincast.interface.choice_postgres import choice_of
from machincast.interface.default_screen import UPCOMING_LINES_AT_LEAST
from machincast.interface.deleted_elements import DeletedElementsWindow
from machincast.interface.disk_space import DiskSpaceWindow
from machincast.interface.display import NUMBERS
from machincast.interface.external_backup import ExternalBackupWindow
from machincast.interface.fine_settings_postgres import PostgresFineSettings
from machincast.interface.grid_check import GridCheckWindow
from machincast.interface.grid_check_postgres import PostgresGridCheck
from machincast.interface.indexing_status import StatusWindow
from machincast.interface.maintenance_postgres import PostgresMaintenance
from machincast.interface.plugin_questions_postgres import asking
from machincast.interface.plugins_page import Offered, PluginWindow
from machincast.interface.preferences import INTERFACE, SERVICE, Kind, PreferencesWindow, Settings
from machincast.interface.preview import PreviewWindow
from machincast.interface.preview_postgres import PostgresPreview
from machincast.interface.public_format_postgres import PostgresPublicFormat
from machincast.interface.saved_views import SavedViews, ViewsWindow
from machincast.interface.saved_views_postgres import PostgresSavedViews
from machincast.interface.saved_views_repository import SavedView
from machincast.interface.tab_widget import TabWidget
from machincast.plugins import schema
from tests import screenshots
from tests.database_fixtures import sample_database_parameters
from tests.screenshots import Opened

SIZES = ((1280, 800), (1024, 700))
"""Les tailles de la fenêtre principale : celle des captures, et celle d'un petit écran."""
CONTROLLER = "500 Series Chipset Family On-Package High Definition Audio (HD Audio)"
"""Le nom d'un contrôleur de carte mère, que ses sorties et ses entrées portent toutes
(https://github.com/dascritch/machincast/issues/1033)."""
OUTPUTS = (
	Device("antenne", f"{CONTROLLER} HDMI / DisplayPort 1 Output"),
	Device("casque", f"{CONTROLLER} HDMI / DisplayPort 2 Output"),
)
INPUTS = (Device("micro", f"{CONTROLLER} Stereo Microphone"), Device("micro-2", f"{CONTROLLER} Digital Microphone"))
"""Les périphériques du tour, aux noms longs, jamais ceux du poste."""
SCREEN = {
	"name": "petit",
	"x": 0,
	"y": 0,
	"width": 1024,
	"height": 700,
	"logicalDpi": 96,
	"logicalBaseDpi": 96,
	"dpr": 1.0,
}
"""L'écran virtuel que main() donne à Qt : celui du plus petit poste, où s'ouvrent les autres fenêtres."""
FONTS = (1.0, 4 / 3)
"""La police du poste, puis agrandie d'un tiers, comme de 9 à 12 points."""
MARKUP = re.compile(r"<(b|p|a|ul|li|br|i|span)\b")
LABEL, FIELD = QFormLayout.ItemRole.LabelRole, QFormLayout.ItemRole.FieldRole
FEWER_LINES = {"sounds_table": UPCOMING_LINES_AT_LEAST - 1}
"""Le tableau de l'onglet Antenne se tasse, et sa barre de défilement peut cacher une ligne : l'onglet Airplay les montre
toutes (https://github.com/dascritch/machincast/issues/1032)."""
Measure = Callable[[QWidget], Iterator[tuple[str, int, int]]]
"""Pour un élément, chaque texte, avec la place qu'il a et celle qu'il demande, en pixels."""


# ─── Mesurer ───────────────────────────────────────────────


def plain(text: str) -> str:
	"""Le texte tel qu'il s'affiche : sans balises, ni les « & » des raccourcis."""
	if MARKUP.search(text) is not None:
		document = QTextDocument()
		document.setHtml(text)
		return document.toPlainText()
	return re.sub(r"&(.)", r"\1", text)


def _advance(widget: QWidget, text: str) -> int:
	return widget.fontMetrics().horizontalAdvance(plain(text))


def _label(widget: QWidget) -> Iterator[tuple[str, int, int]]:
	assert isinstance(widget, QLabel)
	if widget.wordWrap():
		yield widget.text(), widget.height(), widget.heightForWidth(widget.width())
		return
	hint = widget.sizeHint()
	yield widget.text(), widget.width(), hint.width()
	yield widget.text(), widget.height(), hint.height()


def _title(widget: QWidget) -> Iterator[tuple[str, int, int]]:
	"""Le titre du calendrier a une forme courte : il n'est coupé que si elle l'est."""
	assert isinstance(widget, Title)
	yield widget.shown(), widget.width(), widget.width() + widget.shown().count("…")


def _button(widget: QWidget) -> Iterator[tuple[str, int, int]]:
	assert isinstance(widget, QPushButton | QCheckBox | QRadioButton)
	needed = _advance(widget, widget.text())
	if isinstance(widget, QCheckBox | QRadioButton):
		needed += widget.style().pixelMetric(QStyle.PixelMetric.PM_IndicatorWidth)
	if not widget.icon().isNull():
		needed += widget.iconSize().width()
	yield widget.text(), widget.width(), needed
	yield widget.text(), widget.height(), widget.fontMetrics().height()


def _tool_button(widget: QWidget) -> Iterator[tuple[str, int, int]]:
	"""Un bouton réduit à son icône a son texte dans son infobulle."""
	assert isinstance(widget, QToolButton)
	if (widget.icon().isNull()) or (widget.toolButtonStyle() != Qt.ToolButtonStyle.ToolButtonIconOnly):
		yield widget.text(), widget.width(), _advance(widget, widget.text())


def _combo(widget: QWidget) -> Iterator[tuple[str, int, int]]:
	assert isinstance(widget, QComboBox)
	option = QStyleOptionComboBox()
	widget.initStyleOption(option)
	field = widget.style().subControlRect(
		QStyle.ComplexControl.CC_ComboBox, option, QStyle.SubControl.SC_ComboBoxEditField, widget
	)
	# Le nom abrégé d'une DeviceChoice : l'entier est dans son infobulle.
	yield option.currentText, field.width(), _advance(widget, option.currentText)


def _spin_box(widget: QWidget) -> Iterator[tuple[str, int, int]]:
	assert isinstance(widget, QAbstractSpinBox)
	yield widget.text(), widget.lineEdit().width(), _advance(widget, widget.text())


def _placeholder(widget: QWidget) -> Iterator[tuple[str, int, int]]:
	"""Un texte saisi défile ; l'indication d'un champ vide, non."""
	assert isinstance(widget, QLineEdit)
	if widget.text() == "":
		yield widget.placeholderText(), widget.contentsRect().width(), _advance(widget, widget.placeholderText())


def _group(widget: QWidget) -> Iterator[tuple[str, int, int]]:
	assert isinstance(widget, QGroupBox)
	yield widget.title(), widget.width() - sections.title_left(widget), sections.title_width(widget)


def _header(widget: QWidget) -> Iterator[tuple[str, int, int]]:
	assert isinstance(widget, QHeaderView)
	model = widget.model()
	if (widget.orientation() == Qt.Orientation.Vertical) or (model is None):
		return
	for section in range(widget.count()):
		if not widget.isSectionHidden(section):
			title = str((model.headerData(section, Qt.Orientation.Horizontal)) or (""))
			yield title, widget.sectionSize(section), _advance(widget, title)


def _tabs(widget: QWidget) -> Iterator[tuple[str, int, int]]:
	assert isinstance(widget, QTabBar)
	for index in range(widget.count()):
		if widget.isTabVisible(index):
			yield widget.tabText(index), widget.tabRect(index).width(), _advance(widget, widget.tabText(index))


def _table(widget: QWidget) -> Iterator[tuple[str, int, int]]:
	assert isinstance(widget, QAbstractItemView)
	lines = FEWER_LINES.get(widget.objectName(), table_height.LINES)
	yield "tableau", widget.viewport().height(), lines * table_height.row_height(widget)


MEASURES: tuple[tuple[type[QWidget], Measure], ...] = (
	(Title, _title),
	(QLabel, _label),
	(QPushButton, _button),
	(QCheckBox, _button),
	(QRadioButton, _button),
	(QToolButton, _tool_button),
	(QComboBox, _combo),
	(QAbstractSpinBox, _spin_box),
	(QLineEdit, _placeholder),
	(QGroupBox, _group),
	(QHeaderView, _header),
	(QTabBar, _tabs),
	(QAbstractItemView, _table),
)
"""La mesure de chaque genre d'élément, le premier qui convient."""


def _measured(widget: QWidget) -> Iterator[tuple[str, int, int]]:
	if (not widget.isVisible()) or (widget.visibleRegion().isEmpty()):
		return iter(())
	for kind, measure in MEASURES:
		if isinstance(widget, kind):
			return measure(widget)
	return iter(())


def _too_wide(root: QWidget) -> Iterator[str]:
	"""Un écran se parcourt de haut en bas, jamais de gauche à droite."""
	for area in root.findChildren(QScrollArea):
		if (area.isVisible()) and (area.horizontalScrollBar().maximum() > 0):
			yield f"{area.objectName()} : défile en largeur, de {area.horizontalScrollBar().maximum()} pixels"


def _one_line(beside: QLayoutItem, line: int) -> bool:
	"""Le champ n'a qu'une ligne : ni liste, ni texte passé à la ligne."""
	widgets = [beside.widget()]
	inner = beside.layout()
	if inner is not None:
		widgets = [inner.itemAt(index).widget() for index in range(inner.count())]
	wrapped = [
		found for found in widgets if (isinstance(found, QLabel)) and (found.heightForWidth(found.width()) > 1.5 * line)
	]
	return (wrapped == []) and (beside.geometry().height() <= 2.5 * line)


def _uneven_forms(root: QWidget) -> Iterator[str]:
	"""Les intitulés qui ne sont pas à la hauteur du texte de leur champ, sur une ligne."""
	for form in root.findChildren(QFormLayout):
		for row in range(form.rowCount()):
			heading, beside = form.itemAt(row, LABEL), form.itemAt(row, FIELD)
			label = None
			if (heading is not None) and (beside is not None):
				label = heading.widget()
			if (label is not None) and (label.isVisible()):
				place = beside.geometry()
				gap = heading.geometry().center().y() - place.center().y()
				beneath = heading.geometry().bottom() < place.top()
				if (_one_line(beside, label.fontMetrics().height())) and (not beneath) and (abs(gap) > 1):
					yield f"{plain(label.text())} : décalé de {gap} pixels de son champ"


def _plain_tabs(root: QWidget) -> Iterator[str]:
	"""Les onglets que le style soulignerait hors du clavier."""
	for tabs in root.findChildren(QTabWidget):
		if not isinstance(tabs, TabWidget):
			yield f"{tabs.objectName()} : des onglets sans machincast.interface.tab_widget"


def _framed(root: QWidget) -> Iterator[str]:
	"""Les blocs titrés gardés dans leur cadre."""
	for group in root.findChildren(QGroupBox):
		if not group.isFlat():
			yield f"{group.objectName()} : « {group.title()} », dans un cadre, sans machincast.interface.sections"


def _foreign_numbers(root: QWidget) -> Iterator[str]:
	"""Les nombres sans le séparateur décimal de la langue, même hors de ce qui se voit sans défiler."""
	for field in root.findChildren(QDoubleSpinBox):
		if field.locale().decimalPoint() != NUMBERS.decimalPoint():
			yield f"{field.objectName()} : « {field.text()} », sans le séparateur décimal de la langue"


def cut(root: QWidget) -> list[str]:
	"""Les textes et les contrôles visibles de la fenêtre qui n'ont pas la place qu'ils demandent."""
	found = [*_too_wide(root), *_foreign_numbers(root), *_uneven_forms(root), *_plain_tabs(root), *_framed(root)]
	for widget in (root, *root.findChildren(QWidget)):
		for text, given, needed in _measured(widget):
			if (text != "") and (given < needed):
				name = (widget.objectName()) or (type(widget).__name__)
				found.append(f"{name} : « {plain(text)[:70]} », {given} pixels sur {needed}")
	return found


# ─── Ouvrir chaque écran ───────────────────────────────────


class Tour:
	"""Le tour des écrans, avec une police : found réunit ce qui est coupé, écran par écran."""

	def __init__(self, opened: Opened, scale: float, plugins: list[str]) -> None:
		self.opened = opened
		self.window = opened.window
		self.scale = scale
		self.plugins = plugins
		self.found: list[str] = []

	def look(self, screen: str, window: QWidget) -> None:
		screenshots.pause(0.1)
		for line in cut(window):
			self.found.append(f"{screen}, police × {self.scale:.2f} : {line}")

	def look_in_each_size(self, screen: str) -> None:
		screenshots.searched()
		for width, height in SIZES:
			self.window.resize(width, height)
			screenshots.pause(0.1)
			actual = (self.window.width(), self.window.height())
			if actual != (width, height):
				self.found.append(f"{screen}, police × {self.scale:.2f} : {width} × {height} refusé, {actual}")
			self.look(f"{screen}, {width} × {height}", self.window)

	def look_at_window(self, screen: str, window: QWidget) -> None:
		"""La fenêtre à son ouverture, chacun de ses onglets."""
		window.show()
		screenshots.searched()
		screenshots.pause(0.1)
		if not scrolling.screen_of(window).availableGeometry().contains(window.rect()):
			self.found.append(f"{screen}, police × {self.scale:.2f} : sort de l'écran, {window.size().toTuple()}")
		pages = window.findChild(QTabWidget)
		if pages is None:
			self.look(screen, window)
			return
		for index in range(pages.count()):
			pages.setCurrentIndex(index)
			self.look(f"{screen}, page {plain(pages.tabText(index))}", window)

	def visit(self, screen: str, window: QWidget) -> None:
		self.look_at_window(screen, window)
		self.close(window)

	def close(self, window: QWidget) -> None:
		window.close()
		window.deleteLater()
		QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)

	def tabs(self) -> None:
		for kind in screenshots.HELP_SCREENSHOTS:
			screenshots.show_kind(self.window, self.opened.connection, kind)
			shown = self.window.ui.tabs.currentWidget()
			assert shown is not None
			for group in shown.findChildren(QGroupBox):
				if group.property(sections.EXPANDED) is not None:
					expandable.display(group, expanded=True)
			self.look_in_each_size(kind)
			if (kind.startswith("card:")) or (kind in screenshots.CLOSED):
				self.window._close(self.window.ui.tabs.currentIndex())

	def preferences(self, kind: Kind) -> None:
		crossfades = Crossfades(start=timedelta(seconds=2), end=timedelta(seconds=4))
		settings = Settings(
			crossfades, self.opened.audio.device, self.opened.audio.preview, plugins=tuple(self.plugins)
		)
		window = PreferencesWindow(
			settings,
			"pipewire",
			self.window,
			timers=False,
			kind=kind,
			offered=self.window._offered_plugins(),
			sound_ports=self.window.sound_ports,
		)
		self.visit(window.windowTitle(), window)

	def windows(self) -> None:
		"""Les fenêtres du menu « Maintenance », celles que les fiches ouvrent, et celle de chaque plugin."""
		connection, window = self.opened.connection, self.window
		self.visit("Espace disque", DiskSpaceWindow(PostgresMaintenance(connection), window))
		self.visit(
			"Sauvegarder sur un support externe",
			ExternalBackupWindow(PostgresMaintenance(connection), window.backing_up, None, window),
		)
		for topic in (public_title.PUBLIC_NAME, public_title.SOUNDS):
			self.visit(topic.title, public_title.Help(QLineEdit(window), topic))
		titles = PluginWindow(Offered("public_title", "Titrage public", "1.0", "", ()), window)
		titles.offer_settings(public_title.SoundsFormat(PostgresPublicFormat(self.opened.connection), titles))
		self.visit("Format des sonores", titles)
		self.visit(
			"Vérifier la grille",
			GridCheckWindow(
				PostgresGridCheck(connection),
				window.ports.tabs.calendar.grid,
				asking(connection),
				FixedClock(screenshots.NOW),
				window,
			),
		)
		self.visit("Éléments supprimés", DeletedElementsWindow(PostgresMaintenance(connection), window))
		kept = SavedViews(PostgresSavedViews(connection), window)
		kept.save(SavedView("airplay", "Matinale, sans les identifiants de la station"))
		self.visit("Vues enregistrées", ViewsWindow(kept, "airplay", window))
		for criterion in sound_criteria.offered(window):
			self.visit(criterion.title, sound_criteria.CriterionDialog(criterion, window))
		self.visit("Statut des indexations", StatusWindow(PostgresMaintenance(connection), window))
		self.visit("Compte de l'intranet", ApiUserDialog(window, PostgresAccounts(connection).name_taken, None))
		for title, source in window._tabs():
			self.visit(f"Choix, {title}", choice_of(connection, source, "", window))
		configuration = load_configuration(self.opened.configuration)
		for plugin in window._offered_plugins():
			if plugin.name in self.plugins:
				self.visit(f"Plugin {plugin.label}", PluginWindow(plugin, window, configuration))

	def preview(self) -> None:
		window = PreviewWindow(
			PostgresPreview(self.opened.connection),
			PostgresFineSettings(self.opened.connection),
			self.opened.audio,
			self.opened.configuration,
			sound_ports=self.window.sound_ports,
		)
		window.listen_on_air("Café Noir – Nuit blanche")
		self.look_at_window("Moniteur de l'antenne", window)
		window.preview(self.opened.demonstration.sounds["respiration"])
		window.fine.header.setChecked(True)
		self.look_at_window("Pré-écoute", window)
		self.close(window)


def bundled_plugins() -> dict[str, Path]:
	"""Les plugins livrés avec MachinCast, par nom."""
	found = {}
	for directory in sorted((screenshots.ROOT / "plugins").iterdir()):
		if (directory / "manifest.json").is_file():
			found[directory.name] = directory
	return found


def every_screen() -> list[str]:
	"""Ce qui est coupé dans tous les écrans, avec chaque police."""
	application = screenshots.ready_application()
	plugins = bundled_plugins()
	font = application.font()
	points = font.pointSizeF()
	found = []
	for scale in FONTS:
		font.setPointSizeF(points * scale)
		QApplication.setFont(font)
		with screenshots.opened_demonstration(list(plugins), outputs=OUTPUTS, inputs=INPUTS) as opened:
			opened.window.show()
			tour = Tour(opened, scale, list(plugins))
			steps = (tour.tabs, *(functools.partial(tour.preferences, kind) for kind in (INTERFACE, SERVICE)))
			for step in (*steps, tour.windows, tour.preview):
				step()
			found += tour.found
	return found


def main(arguments: list[str]) -> int:
	with tempfile.NamedTemporaryFile("w", suffix=".json", encoding="utf-8") as screen:
		json.dump({"screens": [SCREEN]}, screen)
		screen.flush()
		os.environ["QT_QPA_PLATFORM"] = f"offscreen:configfile={screen.name}"
		screenshots.ready_application()
	url = url_yoyo(*sample_database_parameters())
	migrated = []
	for directory in bundled_plugins().values():
		if schema.apply(url, directory) > 0:
			migrated.append(directory)
	try:
		found = every_screen()
	finally:
		for directory in migrated:
			schema.cancel(url, directory)
	Path(arguments[0]).write_text("\n".join(found), encoding="utf-8")
	return 0


if __name__ == "__main__":
	sys.exit(main(sys.argv[1:]))
