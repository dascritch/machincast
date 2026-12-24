"""Les lignes de l'onglet Airplay (https://github.com/dascritch/machincast/issues/780).

Deux mois d'archives font 35 000 passages. Une QStandardItem par cellule, dates mises en forme et accents retirés,
figeait l'interface plusieurs secondes, à chaque relecture. Les cellules d'un passage ne s'écrivent donc que lorsqu'on
les lit : la vue pour les lignes qu'elle montre, le filtre et le tri d'une colonne de texte pour toutes, une seule fois.

Le filtre et le tri se font ici, et non dans un QSortFilterProxyModel, qui redemanderait chaque cellule à Python à
chaque comparaison. Ils suivent FilterWithoutAccents : sans tenir compte des majuscules ni des accents.
"""

from collections.abc import Callable
from dataclasses import dataclass
from functools import cached_property
from typing import Any

from PySide6.QtCore import QObject, Qt

from machincast.interface.airplay import DisplayedPlay
from machincast.interface.default_screen import ITEM, LOCATION, play_cells, play_items, play_location
from machincast.interface.lists import LinesTable, Roles, without_accents


@dataclass(eq=False)
class PlayLine:
	"""Un passage, et ce que la table en montre, écrit à sa première lecture."""

	play: DisplayedPlay
	dated: bool
	"""Le début et la fin avec leur date, pour les archives."""

	@cached_property
	def cells(self) -> list[str]:
		return play_cells(self.play, dated=self.dated)

	@cached_property
	def folded(self) -> str:
		"""Les cellules sans majuscules ni accents, pour le filtre, relu à chaque lettre tapée ; entre elles, un
		caractère qui ne se tape pas."""
		return without_accents("\0".join(self.cells))

	@cached_property
	def roles(self) -> Roles:
		"""Le texte de chaque cellule, l'élément qu'elle désigne (ITEM), et l'emplacement du sonore (LOCATION)."""
		return {
			Qt.ItemDataRole.DisplayRole: dict(enumerate(self.cells)),
			ITEM: dict(play_items(self.play)),
			LOCATION: {0: play_location(self.play)},
		}


def _start(line: PlayLine) -> float:
	return line.play.start.timestamp()


def _end(line: PlayLine) -> float:
	"""Le passage en cours après les autres."""
	if line.play.end is None:
		return float("inf")
	return line.play.end.timestamp()


def _duration(line: PlayLine) -> tuple[object, ...]:
	"""Le passage en cours, sans durée, avant les autres."""
	return line.play.duration is not None, line.play.duration


MEASURED: dict[int, Callable[[PlayLine], Any]] = {0: _start, 1: _end, 2: _duration}
"""Les colonnes qui se trient par leur valeur ; les autres, par leur texte."""


class PlaysTable(LinesTable):
	def __init__(self, titles: list[str], parent: QObject | None = None) -> None:
		super().__init__(titles, parent)
		self._lines: list[PlayLine] = []
		"""Les passages que garde le filtre."""
		self._all: list[PlayLine] = []
		"""Tous les passages lus, dans l'ordre de la base, puis dans celui des colonnes triées."""
		self.overall = 0
		"""Leur nombre."""
		self._text = ""
		self._column = -1
		self._order = Qt.SortOrder.AscendingOrder

	def show(self, plays: list[DisplayedPlay], *, dated: bool) -> None:
		"""Montre ces passages, à la place des précédents, sous le filtre et dans l'ordre en cours."""
		self._all = [PlayLine(play, dated) for play in plays]
		self.overall = len(plays)
		self.sort(self._column, self._order)

	def sort(self, column: int, order: Qt.SortOrder = Qt.SortOrder.AscendingOrder) -> None:
		"""À valeur égale, les passages gardent l'ordre du tri précédent : trier par titre, puis par artiste, range les
		titres de chaque artiste. Sans colonne (-1), ils restent comme ils sont."""
		self._column = column
		self._order = order
		if column >= 0:
			key = MEASURED.get(column, lambda line: without_accents(line.cells[column]))
			self._all.sort(key=key, reverse=order == Qt.SortOrder.DescendingOrder)
		self._filter()

	def apply_filter(self, text: str) -> None:
		self._text = without_accents(text)
		self._filter()

	def _filter(self) -> None:
		"""Sans filtre, aucune cellule n'est lue."""
		self.beginResetModel()
		self._lines = self._all
		if self._text != "":
			self._lines = [line for line in self._all if self._text in line.folded]
		self.endResetModel()
