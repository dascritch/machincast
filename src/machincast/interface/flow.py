"""Une disposition qui range ses éléments à la suite, et passe à la ligne quand la largeur manque : Qt n'en a pas
(https://github.com/dascritch/machincast/issues/1096), pour les pilules (machincast.interface.pills)."""

from collections.abc import Sequence
from functools import reduce

from PySide6.QtCore import QPoint, QRect, QSize, Qt
from PySide6.QtWidgets import QLayout, QLayoutItem, QWidget

SPACING = 5


def arranged(area: QRect, sizes: Sequence[QSize], spacing: int = SPACING) -> tuple[list[QPoint], int]:
	"""La place de chaque élément dans la zone, et la hauteur qu'ils y prennent. Un élément plus large que la zone a sa
	ligne."""
	places: list[QPoint] = []
	x, y, line = 0, 0, 0
	for size in sizes:
		if (x > 0) and (x + size.width() > area.width()):
			x, y, line = 0, y + line + spacing, 0
		places.append(area.topLeft() + QPoint(x, y))
		x, line = x + size.width() + spacing, max(line, size.height())
	return places, y + line


class Flow(QLayout):
	def __init__(self, parent: QWidget) -> None:
		super().__init__(parent)
		self._items: list[QLayoutItem] = []
		self.setContentsMargins(0, 0, 0, 0)

	def addItem(self, item: QLayoutItem) -> None:
		self._items.append(item)

	def count(self) -> int:
		return len(self._items)

	def itemAt(self, index: int) -> QLayoutItem | None:
		return next(iter(self._items[index : index + 1]), None)

	def takeAt(self, index: int) -> QLayoutItem | None:
		found = self.itemAt(index)
		del self._items[index : index + 1]
		return found

	def expandingDirections(self) -> Qt.Orientation:
		return Qt.Orientation(0)

	def hasHeightForWidth(self) -> bool:
		return True

	def heightForWidth(self, width: int) -> int:
		return arranged(QRect(0, 0, width, 0), self._sizes())[1]

	def setGeometry(self, rect: QRect) -> None:
		super().setGeometry(rect)
		places, _height = arranged(rect, self._sizes())
		for item, place, size in zip(self._shown(), places, self._sizes(), strict=True):
			item.setGeometry(QRect(place, size))

	def sizeHint(self) -> QSize:
		return self.minimumSize()

	def minimumSize(self) -> QSize:
		"""Celle du plus grand de ses éléments : la disposition se resserre jusqu'à un élément par ligne."""
		return reduce(QSize.expandedTo, self._sizes(), QSize(0, 0))

	def _shown(self) -> list[QLayoutItem]:
		"""Un élément caché ne prend pas de place."""
		return [item for item in self._items if not item.isEmpty()]

	def _sizes(self) -> list[QSize]:
		return [item.sizeHint() for item in self._shown()]
