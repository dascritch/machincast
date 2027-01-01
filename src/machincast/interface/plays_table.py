"""Les lignes de l'onglet Airplay (https://github.com/dascritch/machincast/issues/780).

Deux mois d'archives font 35 000 passages. Une QStandardItem par cellule, dates mises en forme et accents retirés,
figeait l'interface plusieurs secondes, à chaque relecture. Les cellules d'un passage ne s'écrivent donc que lorsqu'on
les lit : la vue pour les lignes qu'elle montre, le filtre et le tri d'une colonne de texte pour toutes, une seule fois.

Le filtre et le tri se font ici, et non dans un QSortFilterProxyModel, qui redemanderait chaque cellule à Python à
chaque comparaison. Ils suivent FilterWithoutAccents : sans tenir compte des majuscules ni des accents.
"""

from collections.abc import Callable, Mapping
from datetime import datetime
from functools import cached_property

from PySide6.QtCore import QAbstractTableModel, QModelIndex, QObject, QPersistentModelIndex, Qt

from machincast.interface.default_screen import (
	BANK_COLUMN,
	EVENT_COLUMN,
	ITEM,
	LOCATION,
	play_cells,
	play_items,
	play_location,
)
from machincast.interface.filters import Sieve
from machincast.interface.folding import without_accents
from machincast.interface.plays_repository import DisplayedPlay
from machincast.interface.row_hover import BANK
from machincast.shared.play_documents import YES_NO


class PlayLine:
	"""Un passage, et ses cellules, écrites à leur première lecture."""

	def __init__(self, play: DisplayedPlay, *, dated: bool) -> None:
		"""dated : le début et la fin avec leur date, pour les archives."""
		self.play = play
		self.dated = dated

	@cached_property
	def cells(self) -> list[str]:
		return play_cells(self.play, dated=self.dated)

	@cached_property
	def folded(self) -> list[str]:
		"""Les cellules sans majuscules ni accents, pour le filtre, relu à chaque lettre tapée."""
		return [without_accents(cell) for cell in self.cells]

	@property
	def values(self) -> Mapping[str, object]:
		"""Ce que vaut le passage, par clé de colonne, pour les filtres (https://github.com/dascritch/machincast/issues/827)."""
		play = self.play
		return {
			"artist": play.artist,
			"title": play.title,
			"event": play.event,
			"sequence": play.sequence,
			"bank": play.bank,
			"hidden": YES_NO[play.hidden],
			"sound": play.id_sound,
		}


def _start(line: PlayLine) -> float:
	return line.play.start.timestamp()


def _end(line: PlayLine) -> float:
	"""Le passage en cours après les autres."""
	if line.play.end is None:
		return float("inf")
	return line.play.end.timestamp()


def _duration(line: PlayLine) -> float:
	"""Le passage en cours, sans durée, avant les autres."""
	if line.play.duration is None:
		return -1.0
	return line.play.duration.total_seconds()


MEASURED: dict[int, Callable[[PlayLine], float | str]] = {0: _start, 1: _end, 2: _duration}
"""Les colonnes qui se trient par leur valeur ; les autres, par leur texte."""


class PlaysTable(QAbstractTableModel):
	def __init__(self, titles: list[str], parent: QObject | None = None) -> None:
		super().__init__(parent)
		self.titles = titles
		self._lines: list[PlayLine] = []
		"""Tous les passages lus, dans l'ordre de la base, puis dans celui des colonnes triées."""
		self._shown: list[PlayLine] = []
		"""Ceux que garde le filtre."""
		self._text = ""
		self._sieve = Sieve()
		self._column = -1
		self._order = Qt.SortOrder.AscendingOrder

	@property
	def overall(self) -> int:
		"""Le nombre de passages lus, filtre compris."""
		return len(self._lines)

	def plays(self) -> list[DisplayedPlay]:
		"""Tous les passages lus, filtrés ou non."""
		return [line.play for line in self._lines]

	def events(self) -> dict[str, int]:
		"""L'identifiant de chaque événement des passages lus, par son nom : un export en garde la couleur."""
		items = [play_items(line.play).get(EVENT_COLUMN) for line in self._lines]
		return {name: identifier for _category, identifier, name in filter(None, items)}

	def show(self, plays: list[DisplayedPlay], sieve: Sieve, *, dated: bool) -> None:
		"""Montre ces passages, à la place des précédents, sous le texte et dans l'ordre en cours."""
		self._sieve = sieve
		self._lines = [PlayLine(play, dated=dated) for play in plays]
		self.sort(self._column, self._order)

	def sort(self, column: int, order: Qt.SortOrder = Qt.SortOrder.AscendingOrder) -> None:
		"""À valeur égale, les passages gardent l'ordre du tri précédent : trier par titre, puis par artiste, range les
		titres de chaque artiste. Sans colonne (-1), ils restent comme ils sont."""
		self._column = column
		self._order = order
		if column >= 0:
			key = MEASURED.get(column, lambda line: without_accents(line.cells[column]))
			self._lines.sort(key=key, reverse=order == Qt.SortOrder.DescendingOrder)
		self._filter()

	def apply_filter(self, text: str, sieve: Sieve) -> None:
		self._text = without_accents(text)
		self._sieve = sieve
		self._filter()

	def _keeps(self, line: PlayLine) -> bool:
		with_text = (self._text == "") or (any(self._text in cell for cell in line.folded))
		return (with_text) and (self._sieve.keeps(line.values))

	def shown(self) -> set[tuple[datetime, str | None]]:
		"""Le début et l'emplacement des passages montrés : un export ne garde qu'eux."""
		return {(line.play.start, line.play.location) for line in self._shown}

	def line(self, row: int) -> PlayLine:
		return self._shown[row]

	def _filter(self) -> None:
		self.beginResetModel()
		self._shown = [line for line in self._lines if self._keeps(line)]
		self.endResetModel()

	def rowCount(self, parent: QModelIndex | QPersistentModelIndex = QModelIndex()) -> int:  # noqa: B008
		if parent.isValid():
			return 0
		return len(self._shown)

	def columnCount(self, parent: QModelIndex | QPersistentModelIndex = QModelIndex()) -> int:  # noqa: B008
		if parent.isValid():
			return 0
		return len(self.titles)

	def headerData(self, section: int, orientation: Qt.Orientation, role: int = Qt.ItemDataRole.DisplayRole) -> object:
		if (orientation == Qt.Orientation.Horizontal) and (role == Qt.ItemDataRole.DisplayRole):
			return self.titles[section]
		return None

	def data(self, index: QModelIndex | QPersistentModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> object:
		"""Le texte de la cellule, l'élément qu'elle désigne (ITEM), et, pour la première, l'emplacement du sonore
		(LOCATION)."""
		if (not index.isValid()) or (index.row() >= len(self._shown)):
			return None
		line = self._shown[index.row()]
		if role == Qt.ItemDataRole.DisplayRole:
			return line.cells[index.column()]
		if (role == BANK) and (index.column() == BANK_COLUMN):
			return line.cells[BANK_COLUMN]
		if role == ITEM:
			return play_items(line.play).get(index.column())
		if (role == LOCATION) and (index.column() == 0):
			return play_location(line.play)
		return None
