"""Le nom d'un bloc du calendrier, dans la place qu'il a (https://github.com/dascritch/machincast/issues/978).

fitted() donne les lignes entières qui tiennent dans le bloc, chacune finie par « … » si elle est trop longue. Dans un
bloc plus bas qu'une ligne, celui d'un journal d'un quart d'heure, la première rapetisse à sa hauteur ; plus bas que
SMALLEST pixels, le bloc n'a plus de nom, que son infobulle garde.
"""

from dataclasses import dataclass

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QFont, QFontInfo, QFontMetricsF, QPainter

SMALLEST = 8
"""Le plus petit nom encore lisible, en pixels."""
MARGIN = 3.0
"""Pixels entre le bord gauche d'un bloc et son nom."""


@dataclass(frozen=True)
class Label:
	text: str
	font: QFont
	frame: QRectF
	"""Le bloc."""

	def paint(self, painter: QPainter) -> None:
		"""Écrit le nom en haut du bloc, ou à mi-hauteur d'un bloc plus bas que lui, sans en déborder ; sa couleur est
		celle du peintre."""
		top = min(self.frame.top() + 1, self.frame.center().y() - QFontMetricsF(self.font).height() / 2)
		painter.save()
		painter.setClipRect(self.frame, Qt.ClipOperation.IntersectClip)
		painter.setFont(self.font)
		painter.drawText(
			QRectF(self.frame.left() + MARGIN, top, self.frame.width(), self.frame.height()),
			int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextDontClip),
			self.text,
		)
		painter.restore()


def fitted(name: str, frame: QRectF, font: QFont) -> Label:
	"""Ce que le bloc montre de son nom, un texte vide s'il n'en a pas la place."""
	size = min(QFontInfo(font).pixelSize(), int(frame.height()))
	if size < SMALLEST:
		return Label("", font, frame)
	font = QFont(font)
	font.setPixelSize(size)
	metrics = QFontMetricsF(font)
	count = max(1, int((frame.height() - 2) // metrics.height()))
	width = frame.width() - MARGIN - 2
	shown = [metrics.elidedText(line, Qt.TextElideMode.ElideRight, width) for line in name.split("\n")[:count]]
	return Label("\n".join(shown), font, frame)
