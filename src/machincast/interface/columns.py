"""Colonnes des tableaux de l'interface (https://github.com/dascritch/machincast/issues/207).

Chaque tableau, QTableView ou QTreeView, est une vue, nommée par sa clé : « liste-sonores », « recherche »,
« fiche-banque-sonores »… Colonnes s'y attache, et :

- ajuste les colonnes à leur contenu (resizeColumnToContents) à chaque lecture du tableau : modèle remis à zéro,
  lignes ajoutées ou réordonnées. C'est un ajustement ponctuel, et non le mode ResizeToContents de Qt, qui ignore le
  contenu quand l'en-tête vertical est masqué, et interdit d'élargir une colonne à la main. Qt mesure les lignes
  visibles du tableau, puis leurs voisines, jusqu'à FITTED_ROWS : un tableau caché, dans un onglet pas encore ouvert, est
  ajusté quand il se montre ou change de taille. Une recherche et une liste, longues, ne mesurent que le plus large de
  leurs plus longs textes (longest). Une fois une colonne élargie à la main, l'ajustement s'arrête pour la vue, jusqu'à
  « Rétablir les colonnes » ;
- laisse déplacer une colonne en glissant son titre (setSectionsMovable) ;
- propose au clic droit sur les titres le menu des colonnes (menu) : une entrée à cocher par colonne, dans l'ordre
  affiché, la dernière colonne montrée restant inactive, puis « Rétablir les colonnes », qui remet l'ordre et les
  colonnes d'origine, oublie les largeurs et réajuste ;
- garde la disposition de la vue (QHeaderView.saveState : ordre, colonnes cachées, largeurs) dans les réglages du
  compte, fichier(), un fichier .ini hors du machincast.toml du poste : chacun garde ses vues. Une disposition gardée
  pour d'autres colonnes, d'une version précédente, est oubliée. L'indicateur de tri n'est pas repris : chaque vue
  garde le tri qu'elle a à l'ouverture ;
- propose au clic droit dans le tableau « Exporter ce tableau… » (https://github.com/dascritch/machincast/issues/329),
  après les entrées de sa ligne, s'il en a (line_menu) : un sélecteur de fichier (choose_file), puis le
  tableau tel qu'il est affiché (table), en CSV ou dans le format d'un plugin (table_formats) : les colonnes montrées,
  dans leur ordre, et les lignes que garde le filtre, dans l'ordre du tri. La barre d'état de la fenêtre dit où il est
  enregistré, ou pourquoi il ne l'est pas. Un export ne remplace jamais un fichier sonore
  (https://github.com/dascritch/machincast/issues/96).

Chaque tableau est retenu (of_widget), avec le dernier qui a eu le focus : le menu « Tableau » de la fenêtre agit sur
celui de l'onglet affiché (https://github.com/dascritch/machincast/issues/528).
"""

import logging
import os
import tempfile
import weakref
from collections.abc import Callable, Iterable
from pathlib import Path

from PySide6.QtCore import QByteArray, QEvent, QModelIndex, QObject, QPoint, QSettings, Qt, QTimer
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
	QAbstractItemView,
	QFileDialog,
	QHeaderView,
	QMainWindow,
	QMenu,
	QTableView,
	QTreeView,
	QWidget,
)

from machincast import created_files
from machincast.i18n import _
from machincast.interface import row_hover
from machincast.interface.table_formats import CSV, offered, save, with_extension
from machincast.plugins.tables import Cell, Table

log = logging.getLogger(__name__)

FILE: Path | None = None
"""Le fichier des réglages des vues ; None : celui du compte, sous $XDG_CONFIG_HOME. Les tests le remplacent."""
FILE_NAME = Path("machincast") / "vues.ini"
REINSTATE = _("Reset the columns")
PROPERTY = "vue"
"""Propriété de l'en-tête qui porte le nom de sa vue."""
EXPORT = _("Export this table…")
_REGISTERED: "weakref.WeakSet[Columns]" = weakref.WeakSet()
_FOCUSED: "dict[str, weakref.ref[Columns]]" = {}
"""Le dernier tableau qui a eu le focus, sous la clé « last »."""
FITTED_ROWS = 1000
"""Les lignes que mesure un ajustement des colonnes, celles de Qt : mille lignes prennent plus d'un dixième de seconde."""
MARGIN = 4
"""Les pixels ajoutés au plus large des longs textes : le trait qui sépare deux cellules, et de quoi ne pas couper un texte
de même longueur, mais aux lettres un peu plus larges."""
ANNOUNCEMENT_DURATION = 10000
"""Millisecondes pendant lesquelles la barre d'état dit ce que l'export a donné."""


def choose_file(parent: QWidget, offers: str, filters: list[str]) -> tuple[Path, str] | None:
	"""Le fichier où exporter le tableau, et le filtre choisi, qui en donne le format ; None si le choix est abandonné. Les
	tests le remplacent."""
	path, filter_ = QFileDialog.getSaveFileName(
		parent, _("Export this table"), str(Path.home() / offers), ";;".join(filters)
	)
	if path == "":
		return None
	return Path(path), filter_


FALLBACK = Path(tempfile.gettempdir()) / f"machincast-{os.getuid()}" / FILE_NAME
"""Les réglages des vues d'une session dont le fichier n'est pas de MachinCast : un fichier d'exécution."""


def file() -> Path:
	"""Les réglages des vues du compte : $XDG_CONFIG_HOME/machincast/vues.ini, ou ~/.config/machincast/vues.ini."""
	if FILE is not None:
		return FILE
	root = Path.home() / ".config"
	configuration = os.environ.get("XDG_CONFIG_HOME", "")
	if configuration != "":
		root = Path(configuration)
	return root / FILE_NAME


_KEPT: set[Path] = set()
"""Les fichiers des vues déjà vérifiés et inscrits dans la liste des fichiers créés, par ce processus."""


def settings() -> QSettings:
	"""Les réglages des vues, inscrits dans la liste des fichiers créés (https://github.com/dascritch/machincast/issues/652).
	Un fichier qui existe hors de la liste n'est jamais touché : les vues se règlent alors, le temps de la session,
	dans un fichier d'exécution du répertoire temporaire, et le log le dit une fois."""
	path = file()
	if path not in _KEPT:
		try:
			created_files.check(path)
		except created_files.NotCreatedByMachinCast as error:
			log.warning(_("view settings kept for this session only: {error}").format(error=error))
			FALLBACK.parent.mkdir(parents=True, exist_ok=True)
			return QSettings(str(FALLBACK), QSettings.Format.IniFormat)
		created_files.record([path])
		_KEPT.add(path)
	return QSettings(str(path), QSettings.Format.IniFormat)


def header(view: QAbstractItemView) -> QHeaderView:
	if isinstance(view, QTreeView):
		return view.header()
	assert isinstance(view, QTableView)
	return view.horizontalHeader()


def _nothing(_menu: QMenu, _index: QModelIndex) -> None:
	"""Un tableau sans filtres."""


class Columns(QObject):
	"""Les colonnes d'une vue : ajustées, déplaçables, à montrer ou cacher, gardées dans les réglages du compte."""

	def __init__(self, view: QAbstractItemView, name: str, hidden: Iterable[int] = ()) -> None:
		"""hidden : les colonnes cachées à l'origine."""
		super().__init__(view)
		self.view = view
		self.name = name
		row_hover.install(view)
		self.header = header(view)
		self.adjusted_list = False
		"""Une colonne a été élargie à la main : l'ajustement au contenu s'arrête."""
		self.longest: Callable[[int], Iterable[int]] | None = None
		"""Les lignes où cette colonne a ses plus longs textes, dont le plus large l'ajuste ; None, Qt mesure les lignes."""
		self._adjustment = False
		self._absent: dict[int, bool] = {}
		"""Les colonnes sans objet, cachées (https://github.com/dascritch/machincast/issues/898), et si le compte les
		avait cachées : elles ne sont jamais gardées cachées dans les réglages."""
		self._loading = False
		self._slides = False
		"""Le bouton de la souris est enfoncé sur les titres : un redimensionnement vient de l'utilisateur. Qt
		redimensionne aussi les colonnes de lui-même, en posant le tableau ou en étirant la dernière colonne."""
		self._adjust_soon = QTimer(self)
		self._adjust_soon.setSingleShot(True)
		self._adjust_soon.setInterval(0)
		self._adjust_soon.timeout.connect(self.adjust)
		self.cell_menu: Callable[[QMenu, QModelIndex], None] = _nothing
		"""Ajoute à ce menu les filtres de la cellule sous le clic droit (https://github.com/dascritch/machincast/issues/827)."""
		self.line_menu: Callable[[QPoint], QMenu | None] | None = None
		self.before_export: Callable[[], None] | None = None
		"""Lit les lignes pas encore lues d'un tableau par pages, avant de l'exporter (https://github.com/dascritch/machincast/issues/383)."""
		"""Le menu de la ligne sous le clic droit, à la position du clic dans le tableau, que le tableau propose ;
		« Exporter ce tableau… » le complète."""
		view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
		view.customContextMenuRequested.connect(self._show_table_menu)
		self.header.setProperty(PROPERTY, name)
		self.header.setSectionsMovable(True)
		self.header.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
		self.header.customContextMenuRequested.connect(self._show_menu)
		for column in hidden:
			self.header.setSectionHidden(column, True)
		self._origin = QByteArray(self.header.saveState())
		self.restore()
		self.header.sectionMoved.connect(lambda *_: self.save())
		self.header.sectionResized.connect(self._resized)
		model = view.model()
		for signal in (model.modelReset, model.rowsInserted, model.layoutChanged):
			signal.connect(lambda *_: self._adjust_soon.start())
		view.installEventFilter(self)
		# Gardé ici : pendant la destruction du tableau, l'en-tête peut disparaître avant ses derniers événements.
		self._titles = self.header.viewport()
		self._titles.installEventFilter(self)
		self._adjust_soon.start()
		_REGISTERED.add(self)
		# Le tableau détruit, sa vue n'est plus à proposer au menu « Tableau ».
		view.destroyed.connect(lambda *_: _REGISTERED.discard(self))

	def eventFilter(self, object_: QObject, event: QEvent) -> bool:
		"""Un tableau qui se montre, ou change de taille, a de nouvelles lignes visibles à mesurer."""
		if object_ is self._titles:
			if event.type() == QEvent.Type.MouseButtonPress:
				self._slides = True
			else:
				if event.type() == QEvent.Type.MouseButtonRelease:
					self._slides = False
			return False
		if event.type() in (QEvent.Type.Show, QEvent.Type.Resize):
			self._adjust_soon.start()
		if event.type() == QEvent.Type.FocusIn:
			_note_focus(self)
		return False

	def titles(self) -> list[str]:
		"""Les titres des colonnes, dans l'ordre du modèle."""
		model = self.view.model()
		titles = []
		for column in range(model.columnCount()):
			titles.append(str(model.headerData(column, Qt.Orientation.Horizontal)))
		return titles

	def _shown_columns(self) -> list[int]:
		"""Les colonnes montrées, dans l'ordre affiché."""
		order = map(self.header.logicalIndex, range(self.header.count()))
		return [column for column in order if not self.header.isSectionHidden(column)]

	def shown_list(self) -> list[str]:
		"""Les titres des colonnes montrées, dans l'ordre affiché."""
		titles = self.titles()
		return [titles[column] for column in self._shown_columns()]

	def adjust(self) -> None:
		"""Les colonnes à la largeur de leur contenu, tant qu'aucune n'a été élargie à la main."""
		if self.adjusted_list:
			return
		# Une disposition gardée ou rétablie rend à l'en-tête le nombre qu'il avait : il se règle à chaque ajustement.
		self.header.setResizeContentsPrecision(FITTED_ROWS)
		# Colonne par colonne : resizeColumnsToContents rétrécirait aussi la dernière, quand elle s'étire jusqu'au bord.
		self._adjustment = True
		try:
			for column in range(self.header.count()):
				self._fit(column)
		finally:
			self._adjustment = False

	def _fit(self, column: int) -> None:
		view = self.view
		assert isinstance(view, (QTableView, QTreeView))
		if self.longest is None:
			view.resizeColumnToContents(column)
			return
		cells = [view.model().index(row, column) for row in self.longest(column)]
		advance = view.fontMetrics().horizontalAdvance
		widest = max(cells, key=lambda cell: advance(str(cell.data())), default=QModelIndex())
		width = view.sizeHintForIndex(widest).width() + MARGIN
		self.header.resizeSection(column, max(width, self.header.sectionSizeHint(column)))

	def absent(self, columns: set[int]) -> None:
		"""Ces colonnes n'ont pas d'objet : elles se cachent, et reviennent comme le compte les voulait."""
		for column in set(self._absent) - columns:
			self.header.setSectionHidden(column, self._absent.pop(column))
		for column in columns:
			self._absent.setdefault(column, self.header.isSectionHidden(column))
			self.header.setSectionHidden(column, True)

	def display(self, column: int, *, visible: bool) -> None:
		self.header.setSectionHidden(column, not visible)
		self.save()

	def reinstate(self) -> None:
		"""L'ordre et les colonnes d'origine, les largeurs ajustées au contenu ; la disposition gardée est oubliée. Le tri du
		tableau et sa flèche restent, que l'en-tête d'origine n'avait pas encore."""
		header = self.header
		sort = (header.sortIndicatorSection(), header.sortIndicatorOrder())
		shown = header.isSortIndicatorShown()
		self._loading = True
		try:
			header.restoreState(self._origin)
			header.setSortIndicatorShown(shown)
			header.setSortIndicator(*sort)
		finally:
			self._loading = False
		self.adjusted_list = False
		settings().remove(self.name)
		self.adjust()

	def menu(self) -> QMenu:
		"""Le menu des colonnes : une entrée à cocher par colonne, dans l'ordre affiché, puis « Rétablir les
		colonnes »."""
		menu = QMenu(self.view)
		titles = self.titles()
		shown_list = len(self.shown_list())
		for rank in range(self.header.count()):
			column = self.header.logicalIndex(rank)
			action = QAction(titles[column], menu)
			action.setCheckable(True)
			visible = not self.header.isSectionHidden(column)
			action.setChecked(visible)
			# La dernière colonne montrée ne se cache pas : la vue resterait vide.
			action.setEnabled((not visible) or (shown_list > 1))
			action.toggled.connect(lambda ticked, column=column: self.display(column, visible=ticked))
			menu.addAction(action)
		menu.addSeparator()
		menu.addAction(REINSTATE).triggered.connect(self.reinstate)
		return menu

	def _show_menu(self, position: QPoint) -> None:
		self.menu().popup(self.header.mapToGlobal(position))

	def table_menu(self, position: QPoint) -> QMenu:
		"""Le menu du clic droit à cette position du tableau : celui de sa ligne, s'il en a, les filtres de sa cellule,
		puis « Exporter ce tableau… »."""
		menu = None
		if self.line_menu is not None:
			menu = self.line_menu(position)
		if menu is None:
			menu = QMenu(self.view)
		self.cell_menu(menu, self.view.indexAt(position))
		if menu.actions() != []:
			menu.addSeparator()
		menu.addAction(EXPORT).triggered.connect(self.export)
		return menu

	def _show_table_menu(self, position: QPoint) -> None:
		menu = self.table_menu(position)
		menu.exec(self.view.viewport().mapToGlobal(position))
		menu.deleteLater()

	def table(self) -> Table:
		"""Le tableau tel qu'il est affiché : les titres et les cellules des colonnes montrées, dans l'ordre affiché,
		et les lignes montrées, dans l'ordre du tri ; seules les lignes de premier niveau d'un arbre."""
		model = self.view.model()
		# Un tableau lu par pages est exporté en entier (https://github.com/dascritch/machincast/issues/383).
		if self.before_export is not None:
			self.before_export()
		while model.canFetchMore(QModelIndex()):
			model.fetchMore(QModelIndex())
		columns = self._shown_columns()
		rows = []
		for row in range(model.rowCount()):
			# Une ligne masquée par le filtre n'est pas exportée.
			if not ((isinstance(self.view, QTableView)) and (self.view.isRowHidden(row))):
				rows.append(tuple([self._cell(model.index(row, column)) for column in columns]))
		return Table(self.name, tuple(self.shown_list()), tuple(rows))

	def _cell(self, index: QModelIndex) -> Cell:
		"""Son texte, et la couleur que lui donne son délégué, comme celle d'une émission."""
		delegate = self.view.itemDelegate()
		colour = None
		if isinstance(delegate, row_hover.ColouredCells):
			colour = delegate.colour(index)
		return Cell(str((index.data()) or ("")), colour)

	def export(self) -> None:
		"""« Exporter ce tableau… » : le fichier choisi reçoit le tableau, dans le format du filtre choisi, avec son
		extension s'il ne l'a pas."""
		formats = {CSV.filter: CSV, **offered(self.view)}
		choice = choose_file(self.view, f"{self.name}{CSV.extension}", list(formats))
		if choice is None:
			return
		chosen = formats[choice[1]]
		path = with_extension(choice[0], chosen.extension)
		try:
			save(path, chosen.write(self.table()))
		except OSError as error:
			log.error(_("export of table {name} impossible: {error}").format(name=self.name, error=error))
			self._announce(_("Export impossible: {error}").format(error=error))
			return
		self._announce(_("Table exported to {path}.").format(path=path))

	def _announce(self, text: str) -> None:
		window = self.view.window()
		if isinstance(window, QMainWindow):
			window.statusBar().showMessage(text, ANNOUNCEMENT_DURATION)

	def _resized(self, _column: int, _before: int, _after: int) -> None:
		if (self._adjustment) or (self._loading) or (not self._slides):
			return
		self.adjusted_list = True
		self.save()

	def save(self) -> None:
		if self._loading:
			return
		memory = settings()
		memory.beginGroup(self.name)
		memory.setValue("colonnes", self.titles())
		for column, hidden in self._absent.items():
			self.header.setSectionHidden(column, hidden)
		memory.setValue("disposition", self.header.saveState())
		for column in self._absent:
			self.header.setSectionHidden(column, True)
		memory.setValue("largeurs", self.adjusted_list)
		memory.endGroup()

	def restore(self) -> None:
		"""La disposition gardée, si elle est celle de ces colonnes ; le tri de la vue reste le sien."""
		memory = settings()
		memory.beginGroup(self.name)
		columns = memory.value("colonnes")
		arrangement = memory.value("disposition")
		widths = memory.value("largeurs")
		memory.endGroup()
		if (not isinstance(arrangement, QByteArray)) or (_list(columns) != self.titles()):
			return
		self._loading = True
		try:
			if not self.header.restoreState(arrangement):
				log.warning(_("unreadable column layout of view {name}: forgotten").format(name=self.name))
				return
		finally:
			self._loading = False
		self.adjusted_list = str(widths).lower() == "true"


def _list(value: object) -> list[str]:
	"""Une liste lue dans les réglages : QSettings rend une seule valeur, sans liste, pour une liste d'un élément."""
	if isinstance(value, list):
		item_list = []
		for item in value:
			item_list.append(str(item))
		return item_list
	if value is None:
		return []
	return [str(value)]


def _note_focus(columns: Columns) -> None:
	_FOCUSED["last"] = weakref.ref(columns)


def of_widget(container: QWidget | None) -> Columns | None:
	"""Le tableau de cet écran sur lequel agit le menu « Tableau » : celui qui a le focus, sinon le dernier qui l'a
	eu, sinon le premier montré ; None pour un écran sans tableau
	(https://github.com/dascritch/machincast/issues/528)."""
	if container is None:
		return None
	inside_list = []
	for columns in list(_REGISTERED):
		if (container.isAncestorOf(columns.view)) and (columns.view.isVisible()):
			inside_list.append(columns)
	if inside_list == []:
		return None
	for columns in inside_list:
		if columns.view.hasFocus():
			return columns
	last = None
	if "last" in _FOCUSED:
		last = _FOCUSED["last"]()
	if last in inside_list:
		return last
	return inside_list[0]
