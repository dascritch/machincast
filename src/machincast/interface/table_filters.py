"""Les filtres d'un tableau, à l'écran (https://github.com/dascritch/machincast/issues/827).

Au repos, rien de plus qu'un entonnoir au bout du champ « Filtrer… ». Le clic droit sur une cellule propose de ne montrer
qu'elle, ou de la cacher (machincast.interface.filter_words) ; l'entonnoir, ce qui ne dépend pas d'une cellule. Un filtre
posé se lit en pilule, sur une ligne au-dessus du tableau, qui le retire.

L'écran donne ce que filtre chacune de ses cellules, place la ligne des pilules (bar), et se relit quand les filtres
changent (changed) : ils s'ajoutent à son texte.
"""

from collections.abc import Callable, Sequence
from functools import partial
from itertools import chain

from PySide6.QtCore import QModelIndex, QObject, QPoint, Qt, Signal
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QLineEdit, QMenu, QPushButton, QWidget

from machincast.i18n import _
from machincast.interface import icons, sound_criteria
from machincast.interface.columns import Columns
from machincast.interface.filter_words import entries, in_full, said
from machincast.interface.filters import Filter, added
from machincast.interface.pills import Carried, Pill, Pills
from machincast.interface.saved_views import TableViews

FUNNEL = _("Add a filter")
REMOVE = _("Remove this filter")
REMOVE_ALL = _("Remove all the filters")
WITHOUT_TITLE = Filter("title", "")
OF_SOUNDS = ("airplay", "simulation", "search", "sound")
"""Les tableaux qui montrent des sonores."""


class FilterBar(Pills):
	"""Les filtres posés, et de quoi les retirer tous dès qu'il y en a deux."""

	def __init__(self, parent: QWidget) -> None:
		self.all = QPushButton(REMOVE_ALL)
		self.all.setFlat(True)
		super().__init__(parent, self.all)
		self.setObjectName("filter_bar")

	def show_filters(self, filters: Sequence[Filter]) -> None:
		self.all.setVisible(len(filters) > 1)
		self.carry([Carried(filter_, said(filter_), REMOVE, in_full(filter_)) for filter_ in filters])

	def menu(self, pill: Pill) -> QMenu:
		"""Le clic droit sur une pilule."""
		menu = QMenu(self)
		menu.addAction(REMOVE).triggered.connect(pill.remover.click)
		menu.addAction(REMOVE_ALL).triggered.connect(self.all.click)
		return menu

	def _add(self) -> None:
		super()._add()
		pill = self.pills[-1]
		pill.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
		pill.customContextMenuRequested.connect(lambda place: self.menu(pill).popup(pill.mapToGlobal(place)))


class TableFilters(QObject):
	changed = Signal()
	"""Les filtres ne sont plus les mêmes."""

	def __init__(
		self,
		field: QLineEdit,
		columns: Columns,
		read: Callable[[QModelIndex], Sequence[Filter]],
		parent: QWidget,
		table: str,
	) -> None:
		"""field : le champ « Filtrer… ». read : ce que filtrerait la cellule à cet index, aucun filtre si elle n'en
		offre pas. table : ce qui désigne le tableau dans les vues enregistrées (machincast.interface.saved_views) ; s'il
		montre des sonores, l'entonnoir offre ce qui les distingue (machincast.interface.sound_criteria)."""
		super().__init__(parent)
		self.filters: tuple[Filter, ...] = ()
		self.field = field
		self.read = read
		self.table = table
		self.views = TableViews(table, field, columns, self.put)
		self.bar = FilterBar(parent)
		self.bar.hide()
		self.bar.removed.connect(self._remove)
		self.bar.all.clicked.connect(self.clear)
		self.funnel = QAction(icons.icon("filter"), FUNNEL, field)
		self.funnel.triggered.connect(self._show_menu)
		field.addAction(self.funnel, QLineEdit.ActionPosition.TrailingPosition)
		columns.cell_menu = self.offer

	@property
	def choosing(self) -> bool:
		"""Un texte ou un filtre choisit parmi les lignes du tableau."""
		return (self.field.text() != "") or (self.filters != ())

	def put(self, filters: tuple[Filter, ...]) -> None:
		"""Ces filtres, à la place des précédents."""
		self.filters = filters
		self.bar.show_filters(filters)
		self.funnel.setIcon(icons.icon({True: "filter_on", False: "filter"}[filters != ()]))
		self.changed.emit()

	def add(self, filter_: Filter) -> None:
		self.put(added(self.filters, filter_))

	def clear(self) -> None:
		self.put(())

	def _remove(self, filter_: Filter) -> None:
		self.put(tuple(kept for kept in self.filters if kept != filter_))

	def offer(self, menu: QMenu, index: QModelIndex) -> None:
		"""Les filtres de cette cellule, dans le menu de sa ligne, après son premier groupe d'entrées ; rien hors d'une
		ligne."""
		if not index.isValid():
			return
		offered = [self._entry(menu, *entry) for entry in chain.from_iterable(map(entries, self.read(index)))]
		if offered == []:
			return
		following = next((action for action in menu.actions() if action.isSeparator()), None)
		menu.insertSeparator(following)  # type: ignore[arg-type]
		menu.insertActions(following, offered)  # type: ignore[arg-type]

	def menu(self) -> QMenu:
		"""Celui de l'entonnoir."""
		menu = QMenu(self.field)
		if self.table in OF_SOUNDS:
			self._offer_criteria(menu)
		self.views.offer(menu, self.filters, choosing=self.choosing)
		menu.addSeparator()
		remove = menu.addAction(REMOVE_ALL)
		remove.setEnabled(self.filters != ())
		remove.triggered.connect(self.clear)
		return menu

	def _offer_criteria(self, menu: QMenu) -> None:
		menu.addSection(FUNNEL)
		for criterion in sound_criteria.offered(self.field):
			menu.addAction(criterion.entry).triggered.connect(partial(self._ask, criterion))
		menu.addAction(self._entry(menu, *entries(WITHOUT_TITLE)[0]))

	def _ask(self, criterion: sound_criteria.Criterion) -> None:
		"""La fenêtre qui règle ce critère, puis son filtre."""
		dialog = sound_criteria.CriterionDialog(criterion, self.field)
		dialog.accepted.connect(lambda: self.add(dialog.chosen()))
		dialog.open()

	def _entry(self, menu: QMenu, text: str, filter_: Filter) -> QAction:
		entry = QAction(text, menu)
		entry.triggered.connect(lambda: self.add(filter_))
		return entry

	def _show_menu(self) -> None:
		"""Sous l'entonnoir, au bout du champ."""
		menu = self.menu()
		menu.popup(self.field.mapToGlobal(self.field.rect().bottomRight()) - QPoint(menu.sizeHint().width(), 0))
