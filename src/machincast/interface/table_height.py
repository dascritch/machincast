"""La hauteur d'un tableau : au moins 5 lignes (https://github.com/dascritch/machincast/issues/1032).

Un tableau réduit à une ligne ou deux ne dit pas qu'il en a d'autres. hold() lui garde la place de LINES lignes entières,
en plus de ses titres et de sa barre de défilement, selon son style et sa police. Columns le demande pour ses vues, et
scrolling.prepare pour tout tableau, arbre ou liste d'un écran qui défile, où une poignée l'agrandit
(machincast.interface.table_handle).
"""

from PySide6.QtCore import QEvent, QModelIndex, QObject
from PySide6.QtWidgets import QAbstractItemView, QHeaderView, QStyleOptionViewItem, QTableView, QTreeView

LINES = 5
"""Les lignes d'un tableau, au moins."""
REMEASURED = (QEvent.Type.Show, QEvent.Type.FontChange, QEvent.Type.StyleChange)
"""Ce qui change la hauteur d'une ligne, ou suit le remplissage du tableau."""


def row_height(view: QAbstractItemView) -> int:
	"""La hauteur d'une ligne, même d'un tableau vide."""
	if isinstance(view, QTableView):
		return view.verticalHeader().defaultSectionSize()
	option = QStyleOptionViewItem()
	view.initViewItemOption(option)
	return max(view.itemDelegate().sizeHint(option, QModelIndex()).height(), view.sizeHintForRow(0))


def _titles(view: QAbstractItemView) -> int:
	header: QHeaderView | None = None
	if isinstance(view, QTableView):
		header = view.horizontalHeader()
	if isinstance(view, QTreeView):
		header = view.header()
	if (header is None) or (header.isHidden()):
		return 0
	return header.sizeHint().height()


def floor(view: QAbstractItemView) -> int:
	"""La hauteur qui montre LINES lignes entières ; la barre de défilement compte toujours, montrée ou non."""
	bar = view.horizontalScrollBar().sizeHint().height()
	return _titles(view) + LINES * row_height(view) + bar + 2 * view.frameWidth()


class Height(QObject):
	"""Tient la hauteur minimale d'un tableau, son parent ; chosen, celle qu'a voulue l'utilisateur, 0 sans choix."""

	def __init__(self, view: QAbstractItemView) -> None:
		super().__init__(view)
		self.view = view
		self.chosen = 0
		self.ceiling = view.maximumHeight()
		view.installEventFilter(self)
		self.apply()

	def choose(self, height: int) -> None:
		self.chosen = height
		self.apply()

	def apply(self) -> None:
		height = max(floor(self.view), self.chosen)
		self.view.setMaximumHeight(max(self.ceiling, height))
		self.view.setMinimumHeight(height)

	def eventFilter(self, _watched: QObject, event: QEvent) -> bool:
		if event.type() in REMEASURED:
			self.apply()
		return False


def hold(view: QAbstractItemView) -> Height:
	"""La hauteur du tableau, tenue une seule fois."""
	found = view.findChild(Height)
	if isinstance(found, Height):
		return found
	return Height(view)
