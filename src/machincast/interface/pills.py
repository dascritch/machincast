"""Des pilules à la suite, chacune avec son ×, qui la retire : les étiquettes d'un sonore
(https://github.com/dascritch/machincast/issues/1096), les filtres d'un tableau
(https://github.com/dascritch/machincast/issues/827)."""

from collections.abc import Sequence
from typing import NamedTuple

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QToolButton, QWidget

from machincast.interface.flow import Flow

WIDEST = 280
"""La largeur du texte d'une pilule, au plus : au-delà, il est abrégé, et l'infobulle le dit en entier."""
OUTLINE = (
	"QFrame#pill { border: 1px solid palette(mid); border-radius: 10px; background: palette(button); }"
	" QToolButton { border: none; padding: 0px 3px; } QToolButton:hover, QToolButton:focus { font-weight: bold; }"
)


class Carried(NamedTuple):
	"""Ce que porte une pilule."""

	item: object
	text: str
	removal: str
	"""Ce que fait son × ; vide, elle n'en a pas."""
	tooltip: str


class Pill(QFrame):
	def __init__(self, parent: QWidget) -> None:
		super().__init__(parent)
		self.setObjectName("pill")
		self.setStyleSheet(OUTLINE)
		self.item: object = None
		self.caption = QLabel(self)
		self.caption.setTextFormat(Qt.TextFormat.PlainText)
		self.remover = QToolButton(self)
		self.remover.setText("×")
		arrangement = QHBoxLayout(self)
		arrangement.setContentsMargins(9, 2, 5, 2)
		arrangement.setSpacing(3)
		arrangement.addWidget(self.caption)
		arrangement.addWidget(self.remover)

	def carry(self, carried: Carried) -> None:
		self.item = carried.item
		self.caption.setText(self.caption.fontMetrics().elidedText(carried.text, Qt.TextElideMode.ElideRight, WIDEST))
		self.setToolTip(carried.tooltip)
		self.remover.setVisible(carried.removal != "")
		self.remover.setToolTip(carried.removal)
		self.remover.setAccessibleName(carried.removal)


class Pills(QWidget):
	removed = Signal(object)
	"""L'élément dont le × est cliqué."""

	def __init__(self, parent: QWidget, last: QWidget | None = None) -> None:
		"""last : ce qui suit la dernière pilule."""
		super().__init__(parent)
		self.arrangement = Flow(self)
		self.last = (last) or (QWidget(self))
		self.pills: list[Pill] = []
		"""Celles qui servent, puis celles, cachées, qui resserviront : la fiche d'un sonore supprimé garde les boutons
		qu'elle grise, qui ne doivent pas disparaître sous elle."""

	def carry(self, all_carried: Sequence[Carried]) -> None:
		for _missing in range(len(self.pills), len(all_carried)):
			self._add()
		for spare in self.pills[len(all_carried) :]:
			spare.hide()
		for pill, carried in zip(self.pills, all_carried, strict=False):
			pill.carry(carried)
			pill.show()
		self.setVisible(len(all_carried) > 0)

	def _add(self) -> None:
		pill = Pill(self)
		pill.remover.clicked.connect(lambda: self.removed.emit(pill.item))
		self.pills.append(pill)
		self.arrangement.removeWidget(self.last)
		self.arrangement.addWidget(pill)
		self.arrangement.addWidget(self.last)
