"""Le survol d'un tableau, qui teinte la ligne entière (https://github.com/dascritch/machincast/issues/728), et la couleur de la
cellule d'une banque (https://github.com/dascritch/machincast/issues/1312).

Un style qui réagit au survol, comme celui de KDE, teinte ce que Qt dit survolé : la ligne entière dans un arbre, mais la
seule cellule sous la souris dans un tableau (QTableView), même s'il se choisit par lignes. RowHover, son délégué, dit
survolées toutes les cellules de la ligne. Qt redessine déjà la ligne entière d'un tel tableau quand la souris en change.

Fusion ne dessine pas le survol d'un tableau : rien n'y change.
"""

from typing import cast

from PySide6.QtCore import QModelIndex, QPersistentModelIndex, Qt
from PySide6.QtGui import QBrush, QColor, QCursor, QPalette, QStandardItem
from PySide6.QtWidgets import QAbstractItemView, QStyle, QStyledItemDelegate, QStyleOptionViewItem, QTableView

from machincast.shared.colours import bank_colour, readable_text

BANK = Qt.ItemDataRole.UserRole + 100
"""Le nom interne de la banque que dit une cellule : un plugin peut lui donner une couleur
(machincast.shared.colours.bank_colour)."""


def banked(cell: QStandardItem, name: str | None) -> QStandardItem:
	"""La cellule d'une banque ; None, elle n'en dit aucune."""
	cell.setData(name, BANK)
	return cell


class ColouredCells(QStyledItemDelegate):
	"""Le délégué d'un tableau, son parent : la cellule d'une banque prend sa couleur."""

	def initStyleOption(self, option: QStyleOptionViewItem, index: QModelIndex | QPersistentModelIndex) -> None:
		super().initStyleOption(option, index)
		# La couleur de la banque, même pour un délégué qui en donne une autre à l'export, comme celle d'un événement.
		colour = ColouredCells.colour(self, index)
		if colour is not None:
			option.backgroundBrush = QBrush(QColor(colour))
			option.palette.setColor(QPalette.ColorRole.Text, QColor(readable_text(colour)))

	def colour(self, index: QModelIndex | QPersistentModelIndex) -> str | None:
		"""La couleur « #rrggbb » qu'il donne à cette cellule, et qu'un export du tableau garde
		(https://github.com/dascritch/machincast/issues/391) : ici, celle d'une banque."""
		bank = index.data(BANK)
		if bank is None:
			return None
		return bank_colour(bank)


class RowHover(ColouredCells):
	"""Le délégué d'un tableau qui se choisit par lignes."""

	def initStyleOption(self, option: QStyleOptionViewItem, index: QModelIndex | QPersistentModelIndex) -> None:
		"""La ligne sous la souris se relit à chaque dessin : le défilement en change aussi."""
		super().initStyleOption(option, index)
		table = cast(QTableView, self.parent())
		viewport = table.viewport()
		mouse = viewport.mapFromGlobal(QCursor.pos())
		if (viewport.underMouse()) and (table.rowAt(mouse.y()) == index.row()):
			option.state |= QStyle.StateFlag.State_MouseOver


def install(view: QAbstractItemView) -> None:
	"""Les couleurs des banques d'un tableau, et son survol par lignes s'il se choisit par lignes ; un arbre garde le délégué
	de Qt."""
	if (not isinstance(view, QTableView)) or (isinstance(view.itemDelegate(), ColouredCells)):
		return
	by_rows = view.selectionBehavior() == QAbstractItemView.SelectionBehavior.SelectRows
	view.setItemDelegate({False: ColouredCells, True: RowHover}[by_rows](view))
