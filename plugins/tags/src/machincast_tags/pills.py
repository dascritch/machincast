"""Les étiquettes d'un sonore, à la suite, chacune en pilule avec son type, « Ambiance : festif × », que son × retire
(https://github.com/dascritch/machincast/issues/1096)."""

from collections.abc import Sequence

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QToolButton, QWidget

from machincast_tags.flow import Flow
from machincast_tags.tag import Kind, Tag, Vocabulary
from machincast_tags.texts import reserved, t

WIDEST = 280
"""La largeur du texte d'une pilule, au plus : au-delà, il est abrégé, et l'infobulle le dit en entier."""
OUTLINE = (
	"QFrame#tag_pill { border: 1px solid palette(mid); border-radius: 10px; background: palette(button); }"
	" QToolButton { border: none; padding: 0px 3px; } QToolButton:hover, QToolButton:focus { font-weight: bold; }"
)


def described(tag: Tag) -> str:
	return t("{kind}: {name}").format(kind=tag.kind, name=tag.name)


class Pill(QFrame):
	def __init__(self, parent: QWidget) -> None:
		super().__init__(parent)
		self.setObjectName("tag_pill")
		self.setStyleSheet(OUTLINE)
		self.tag = Tag("", "")
		self.caption = QLabel(self)
		self.caption.setTextFormat(Qt.TextFormat.PlainText)
		self.remover = QToolButton(self)
		self.remover.setText("×")
		arrangement = QHBoxLayout(self)
		arrangement.setContentsMargins(9, 2, 5, 2)
		arrangement.setSpacing(3)
		arrangement.addWidget(self.caption)
		arrangement.addWidget(self.remover)

	def carry(self, tag: Tag, kind: Kind) -> None:
		"""Une étiquette d'un type réservé à un plugin se lit, sans ×, et son infobulle dit lequel."""
		self.tag = tag
		text = described(tag)
		self.caption.setText(self.caption.fontMetrics().elidedText(text, Qt.TextElideMode.ElideRight, WIDEST))
		self.setToolTip("\n".join([text, reserved(kind)]).strip())
		self.remover.setVisible(kind.owner == "")
		remove = t("Remove the tag “{tag}”").format(tag=text)
		self.remover.setToolTip(remove)
		self.remover.setAccessibleName(remove)


class Pills(QWidget):
	removed = Signal(object)
	"""L'étiquette dont le × est cliqué."""

	def __init__(self, parent: QWidget) -> None:
		super().__init__(parent)
		self.arrangement = Flow(self)
		self.pills: list[Pill] = []
		"""Celles qui servent, puis celles, cachées, qui resserviront : la fiche d'un sonore supprimé garde les boutons
		qu'elle grise, qui ne doivent pas disparaître sous elle."""

	def show_tags(self, tags: Sequence[Tag], vocabulary: Vocabulary) -> None:
		for _missing in range(len(self.pills), len(tags)):
			self._add()
		for spare in self.pills[len(tags) :]:
			spare.hide()
		for pill, tag in zip(self.pills, tags, strict=False):
			pill.carry(tag, vocabulary.kind(tag.kind))
			pill.show()
		self.setVisible(tags != [])

	def _add(self) -> None:
		pill = Pill(self)
		pill.remover.clicked.connect(lambda: self.removed.emit(pill.tag))
		self.arrangement.addWidget(pill)
		self.pills.append(pill)
