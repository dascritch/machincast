"""Le survol d'un tableau, qui teinte la ligne entière (https://github.com/dascritch/machincast/issues/728).

Un style qui réagit au survol, comme celui de KDE, teinte ce que Qt dit survolé : la ligne entière dans un arbre, mais la
seule cellule sous la souris dans un tableau (QTableView), même s'il se choisit par lignes. RowHover, son délégué, dit
survolées toutes les cellules de la ligne. Qt redessine déjà la ligne entière d'un tel tableau quand la souris en change.

Fusion ne dessine pas le survol d'un tableau : rien n'y change.
"""

from typing import cast

from PySide6.QtCore import QModelIndex, QPersistentModelIndex
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import QAbstractItemView, QStyle, QStyledItemDelegate, QStyleOptionViewItem, QTableView


class RowHover(QStyledItemDelegate):
	"""Le délégué d'un tableau, son parent, qui se choisit par lignes."""

	def initStyleOption(self, option: QStyleOptionViewItem, index: QModelIndex | QPersistentModelIndex) -> None:
		super().initStyleOption(option, index)
		if index.row() == self._hovered():
			option.state |= QStyle.StateFlag.State_MouseOver

	def _hovered(self) -> int:
		"""La ligne sous la souris, relue à chaque dessin : le défilement en change aussi ; -1 sans elle."""
		table = cast(QTableView, self.parent())
		viewport = table.viewport()
		if not viewport.underMouse():
			return -1
		return table.rowAt(viewport.mapFromGlobal(QCursor.pos()).y())


def install(view: QAbstractItemView) -> None:
	"""Le survol par lignes d'un tableau qui se choisit par lignes ; toute autre vue garde celui de Qt."""
	if not isinstance(view, QTableView):
		return
	by_rows = view.selectionBehavior() == QAbstractItemView.SelectionBehavior.SelectRows
	if (by_rows) and (not isinstance(view.itemDelegate(), RowHover)):
		view.setItemDelegate(RowHover(view))
