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
		"""Écrit le nom, sans déborder du bloc ; sa couleur est celle du peintre."""
		painter.save()
		painter.setClipRect(self.frame, Qt.ClipOperation.IntersectClip)
		painter.setFont(self.font)
		place = self.frame.adjusted(MARGIN, 1, -2, -1)
		vertical = Qt.AlignmentFlag.AlignTop
		if place.height() < QFontMetricsF(self.font).height():
			place = self.frame.adjusted(MARGIN, 0, -2, 0)
			vertical = Qt.AlignmentFlag.AlignVCenter
		painter.drawText(place, int(Qt.AlignmentFlag.AlignLeft | vertical | Qt.TextFlag.TextDontClip), self.text)
		painter.restore()


def fitted(name: str, frame: QRectF, font: QFont) -> Label:
	"""Ce que le bloc montre de son nom ; un texte vide s'il n'en a pas la place."""
	place = frame.adjusted(MARGIN, 1, -2, -1)
	lines = name.split("\n")
	count = int(place.height() // QFontMetricsF(font).height())
	if count == 0:
		size = int(frame.height())
		if size < SMALLEST:
			return Label("", font, frame)
		size = min(size, QFontInfo(font).pixelSize())
		font = QFont(font)
		font.setPixelSize(size)
		count = 1
	metrics = QFontMetricsF(font)
	shown = []
	for line in lines[:count]:
		shown.append(metrics.elidedText(line, Qt.TextElideMode.ElideRight, place.width()))
	return Label("\n".join(shown), font, frame)
