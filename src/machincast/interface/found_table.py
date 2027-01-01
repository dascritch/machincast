"""Le tableau d'une recherche, celui de l'onglet Recherche et ceux des listes
(https://github.com/dascritch/machincast/issues/1005, https://github.com/dascritch/machincast/issues/1009, spec § 8.2).

FoundTable demande ses lignes au port de la recherche, hors du fil de l'interface (SearchJob) et par pages : la vue réclame
la suivante en arrivant au bas de la table (https://github.com/dascritch/machincast/issues/383). La base cherche, trie et
compte. Un autre texte ou un autre tri remplace la recherche en cours ; les lignes d'avant restent montrées jusqu'à
l'arrivée des siennes. Ce que chaque tableau montre d'un élément trouvé, et ce qui trie ses colonnes, est son Layout.
"""

import logging
import threading
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from functools import partial
from heapq import nlargest
from typing import Any, assert_never

from PySide6.QtCore import QAbstractTableModel, QModelIndex, QPersistentModelIndex, Qt, Signal
from PySide6.QtWidgets import QWidget

from machincast.i18n import _
from machincast.interface import display, preferences
from machincast.interface.columns import Columns
from machincast.interface.filters import Filter
from machincast.interface.row_hover import BANK
from machincast.interface.search_job import Answer, SearchJob
from machincast.interface.search_repository import After, Column, Criteria, Found, FoundPage, SearchRepository
from machincast.shared.result import Err, Ok

log = logging.getLogger(__name__)

SEARCH_ROWS = 500
"""Les lignes qu'une recherche lit d'un coup : les suivantes se lisent en descendant
(https://github.com/dascritch/machincast/issues/857)."""
SEARCHING = _("Search in progress…")
MEASURED = 200
"""Les textes parmi lesquels une colonne cherche le plus large pour s'ajuster, à chaque page : ceux de toutes les lignes lues
qui ont le plus de caractères. Les mesurer tous gelait l'interface."""


@dataclass(frozen=True)
class Row:
	"""Un élément trouvé, tel qu'un tableau le montre."""

	found: Found
	cells: list[str]
	first: Mapping[int, object]
	"""Ce que porte sa première cellule, par rôle de Qt : une icône, un identifiant."""
	tooltip: str = ""


@dataclass(frozen=True)
class Layout:
	"""Ce qu'un tableau montre d'une recherche."""

	titles: tuple[str, ...]
	sorts: tuple[Column | int, ...]
	"""Ce qui trie chaque colonne ; un nombre, celle d'un plugin, par son rang."""
	row: Callable[[Any], Row]
	"""La ligne d'un élément trouvé, de la sorte que rend la recherche de ce genre."""
	category: str | None = None
	"""Le seul genre que le tableau cherche."""
	hint: str = ""
	"""L'infobulle du premier titre."""

	def with_added(self, titles: Sequence[str]) -> "Layout":
		"""Le même tableau, avec après les siennes les colonnes des plugins, vides pour un élément dont ils ne disent rien."""
		return self._with(titles, range(len(titles)), lambda found: (found.columns) or ([""] * len(titles)))

	def with_optional(self) -> "Layout":
		"""Le même tableau, avec après les siennes les colonnes OPTIONAL."""
		return self._with([title for title, _tooltip in OPTIONAL.values()], tuple(OPTIONAL), _optional)

	def _with(
		self, titles: Sequence[str], sorts: Sequence[Column | int], cells: Callable[[Found], Sequence[str]]
	) -> "Layout":
		def row(found: Found) -> Row:
			shown = self.row(found)
			return replace(shown, cells=[*shown.cells, *cells(found)])

		return replace(self, titles=(*self.titles, *titles), sorts=(*self.sorts, *sorts), row=row)

	def hidden(self) -> list[int]:
		"""Les colonnes cachées tant que le compte ne les demande pas."""
		return [column for column, sort in enumerate(self.sorts) if sort in OPTIONAL]

	def tooltip(self, column: int) -> str:
		"""L'infobulle d'un titre ; vide, aucune."""
		if column == 0:
			return self.hint
		_title, tooltip = OPTIONAL.get(self.sorts[column], ("", ""))
		return tooltip


OPTIONAL: Mapping[Column | int, tuple[str, str]] = {
	Column.CREATED: (_("Creation date"), _("When the sound entered MachinCast, not the date of its file")),
	Column.BANKS: (_("Banks"), ""),
	Column.PLAYS: (
		_("Number of plays"),
		_("Since the sound entered MachinCast, even those the airplay no longer shows"),
	),
}
"""Les colonnes d'un sonore cachées au départ, dans la liste des sonores et l'onglet Recherche
(https://github.com/dascritch/machincast/issues/1031) : ce qui les trie, leur titre et son infobulle."""


def _optional(found: Found) -> list[str]:
	"""Vides pour un élément qui n'est pas un sonore."""
	nothing: dict[int | None, str] = {None: ""}
	plays = nothing.get(found.plays, str(found.plays))
	return [display.dated_hour(found.created_at, ""), found.banks, plays]


def show_in(columns: Columns, model: "FoundTable") -> None:
	"""Ce que les vues d'une recherche ont de commun : un export lit tout, un tri ramène au début, et les colonnes
	s'ajustent vite."""
	columns.before_export = model.read_all
	columns.longest = model.longest
	columns.header.sortIndicatorChanged.connect(columns.view.scrollToTop)


def _keys(rows: list[Row]) -> list[tuple[str, int]]:
	return [(row.found.category, row.found.identifier) for row in rows]


class FoundTable(QAbstractTableModel):
	changed = Signal()
	"""Le compte est à redire : une page est arrivée, la recherche a échoué, elle dure, ou il n'y a plus rien à chercher."""

	def __init__(
		self,
		repository: SearchRepository,
		layout: Layout,
		parent: QWidget | None = None,
		among: Sequence[int] | None = None,
	) -> None:
		"""among : les seuls éléments où chercher ; None, tous."""
		super().__init__(parent)
		self.repository = repository
		self.layout = layout
		self.among = among
		self.criteria: Criteria | None = None
		"""La dernière recherche demandée ; None : il n'y a rien à chercher."""
		self.rows: list[Row] = []
		self.page = FoundPage([])
		"""La dernière page arrivée, pour ses comptes."""
		self.hindrance = ""
		"""Ce qui se dit à la place du compte : la recherche dure, ou la base n'a pas répondu ; rien sinon."""
		self.filters: tuple[Filter, ...] = ()
		"""Ceux des colonnes, que pose l'écran (https://github.com/dascritch/machincast/issues/827)."""
		self._sort: Column | int | None = None
		self._descending = False
		self._reading = 0
		self._job = SearchJob(self)
		self._job.late.connect(partial(self._hinder, SEARCHING))

	def rowCount(self, parent: QModelIndex | QPersistentModelIndex = QModelIndex()) -> int:  # noqa: B008
		if parent.isValid():
			return 0
		return len(self.rows)

	def columnCount(self, parent: QModelIndex | QPersistentModelIndex = QModelIndex()) -> int:  # noqa: B008
		if parent.isValid():
			return 0
		return len(self.layout.titles)

	def headerData(self, section: int, orientation: Qt.Orientation, role: int = Qt.ItemDataRole.DisplayRole) -> object:
		if orientation != Qt.Orientation.Horizontal:
			return None
		if role == Qt.ItemDataRole.DisplayRole:
			return self.layout.titles[section]
		if role == Qt.ItemDataRole.ToolTipRole:
			return (self.layout.tooltip(section)) or (None)
		return None

	def data(self, index: QModelIndex | QPersistentModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> object:
		if (not index.isValid()) or (index.row() >= len(self.rows)):
			return None
		row = self.rows[index.row()]
		if role == Qt.ItemDataRole.DisplayRole:
			return row.cells[index.column()]
		if role == Qt.ItemDataRole.ToolTipRole:
			return (row.tooltip) or (None)
		if role == BANK:
			return self._bank(row, index.column())
		if index.column() == 0:
			return row.first.get(role)
		return None

	def _bank(self, row: Row, column: int) -> str | None:
		"""La banque que dit cette cellule : celle qui est trouvée, ou la seule d'un sonore."""
		if self.layout.sorts[column] in {"bank": (Column.NAME,), "sound": (Column.BANKS,)}.get(row.found.category, ()):
			return row.cells[column]
		return None

	def longest(self, column: int) -> list[int]:
		"""Les lignes où cette colonne a ses plus longs textes, en nombre de caractères."""
		return nlargest(MEASURED, range(len(self.rows)), key=lambda row: len(self.rows[row].cells[column]))

	def searching(self) -> bool:
		return self._job.running()

	def refresh(self, text: str) -> None:
		"""Relit la liste où chercher ce texte : ce que la base ne sait pas se relit aussi (Criteria.reading)."""
		self._reading += 1
		self.search(text)

	def search(self, text: str) -> None:
		"""Cherche ce texte, ou le relit, depuis la première page."""
		self.criteria = Criteria(
			text, self.layout.category, self._sort, self._descending, self.among, self._reading, self.filters
		)
		self._launch(self.criteria, None)

	def clear(self) -> None:
		"""Il n'y a rien à chercher : le tableau se vide aussitôt."""
		self.criteria = None
		self.halt()
		self._arrived(None, Ok(FoundPage([])))

	def halt(self) -> None:
		"""Arrête la recherche en cours, dans la base aussi ; les lignes montrées restent."""
		self._job.halt()

	def sort(self, column: int, order: Qt.SortOrder = Qt.SortOrder.AscendingOrder) -> None:
		"""Un clic sur un titre : une autre recherche du même texte. -1, l'ordre d'avant tout clic."""
		self._sort = (None, *self.layout.sorts)[column + 1]
		self._descending = order == Qt.SortOrder.DescendingOrder
		if self.criteria is not None:
			self.search(self.criteria.text)

	def canFetchMore(self, parent: QModelIndex | QPersistentModelIndex) -> bool:
		return (not parent.isValid()) and (not self.searching()) and (len(self.rows) < self.page.total)

	def fetchMore(self, parent: QModelIndex | QPersistentModelIndex) -> None:
		if (self.canFetchMore(parent)) and (self.criteria is not None):
			last = self.rows[-1].found
			self._launch(self.criteria, After(last.category, last.identifier, len(self.rows)))

	def read_all(self) -> None:
		"""Lit tout ce qui est trouvé, sans rendre la main, pour l'exporter ; OSError dit pourquoi la base ne le permet pas."""
		if self.criteria is None:
			return
		self.halt()
		self._arrived(None, self.repository.page(self.criteria, None, None, threading.Event()))
		if self.hindrance != "":
			raise OSError(self.hindrance)

	def _launch(self, criteria: Criteria, after: After | None) -> None:
		limit = SEARCH_ROWS
		if (criteria.text == "") and (criteria.filters == ()):
			limit = preferences.table_rows()
		self._job.launch(partial(self.repository.page, criteria, limit, after), partial(self._arrived, after))

	def _arrived(self, after: After | None, answer: Answer) -> None:
		"""La réponse de la base : la page qui suit after, ou la première, qui remplace les lignes montrées."""
		hindrance = ""
		match answer:
			case Ok(value=page) if after is None:
				self._replace(page)
			case Ok(value=page):
				self._append(page)
			case Err(error=error):
				log.error(_("search impossible: {error}").format(error=error))
				hindrance = _("Search impossible: {error}").format(error=error)
			case _:
				assert_never(answer)
		self._hinder(hindrance)

	def _hinder(self, hindrance: str) -> None:
		self.hindrance = hindrance
		self.changed.emit()

	def _replace(self, page: FoundPage) -> None:
		"""Les mêmes éléments, relus, changent sur place : la sélection et la place dans le tableau restent."""
		self.page = page
		rows = [self.layout.row(found) for found in page.results]
		if _keys(rows) == _keys(self.rows):
			self.layoutAboutToBeChanged.emit()
			self.rows = rows
			self.layoutChanged.emit()
			return
		self.beginResetModel()
		self.rows = rows
		self.endResetModel()

	def _append(self, page: FoundPage) -> None:
		"""La suite, sans les éléments déjà montrés : renommé entre-temps, l'un d'eux a pu se placer plus loin
		(https://github.com/dascritch/machincast/issues/567). Sans rien de nouveau, tout est lu."""
		shown = set(_keys(self.rows))
		rows = [self.layout.row(found) for found in page.results if (found.category, found.identifier) not in shown]
		if rows == []:
			self.page = replace(self.page, total=len(self.rows))
			return
		self.page = page
		self.beginInsertRows(QModelIndex(), len(self.rows), len(self.rows) + len(rows) - 1)
		self.rows += rows
		self.endInsertRows()
