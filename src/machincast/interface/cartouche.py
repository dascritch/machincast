"""Le cartouche d'un décompte (https://github.com/dascritch/machincast/issues/793).

Un texte court sur un fond arrondi, presque opaque, qui le garde lisible : « reste 1:23 », « début dans 0:08 ». Ses
chiffres s'écrivent dans la police des décomptes, en gras (machincast.counter_font,
https://github.com/dascritch/machincast/issues/732), le reste dans la police du widget. Tout temps restant de l'onglet
Antenne prend cet aspect : au milieu de la frise d'un fichier (machincast.interface.timeline), ou seul, dans un
Cartouche, pour un stream, qui n'a pas de frise, et pour le décompte du prochain sonore.
"""

import re

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainter, QPaintEvent, QPalette, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from machincast.interface import display

MARGIN = 6
"""Points autour du texte, sur son fond."""
COUNTER_RUN = re.compile(r"\d[\d:.,]*")
"""Les chiffres d'un décompte, écrits dans la police des décomptes (https://github.com/dascritch/machincast/issues/732)."""
COUNTER_SCALE = 1.3
"""La taille de la police des décomptes, par rapport à celle du texte."""
VEIL = 225
"""L'opacité du fond, sur 255."""
RADIUS = 4


def runs(text: str, base: QFont) -> list[tuple[str, QFont]]:
	"""Les morceaux du texte, chacun avec sa police : ses chiffres dans celle des décomptes, le reste dans base."""
	counter = display.counter(base, COUNTER_SCALE, bold=True)
	found_runs: list[tuple[str, QFont]] = []
	last = 0
	for found in COUNTER_RUN.finditer(text):
		if found.start() > last:
			found_runs.append((text[last : found.start()], base))
		found_runs.append((found.group(0), counter))
		last = found.end()
	if last < len(text):
		found_runs.append((text[last:], base))
	return found_runs


def text_size(text: str, base: QFont) -> tuple[float, float]:
	"""La largeur et la hauteur du texte, ses morceaux mis bout à bout."""
	width, height = 0.0, 0.0
	for part, font in runs(text, base):
		metrics = QFontMetricsF(font)
		width += metrics.horizontalAdvance(part)
		height = max(height, metrics.height())
	return width, height


def background(text: str, base: QFont, area: QRectF) -> QRectF | None:
	"""Le fond du cartouche, centré dans la zone : le texte, avec une marge ; None sans texte."""
	if text == "":
		return None
	text_width, text_height = text_size(text, base)
	width = min(area.width() - 2, text_width + 2.0 * MARGIN)
	height = min(area.height() - 2, text_height + float(MARGIN))
	centre = area.center()
	return QRectF(centre.x() - width / 2, centre.y() - height / 2, width, height)


def paint(painter: QPainter, text: str, base: QFont, area: QRectF, palette: QPalette) -> None:
	"""Dessine le cartouche au milieu de la zone : son fond, puis ses morceaux, bout à bout."""
	frame = background(text, base, area)
	if frame is None:
		return
	group = QPalette.ColorGroup.Normal
	veil = QColor(palette.color(group, QPalette.ColorRole.Base))
	veil.setAlpha(VEIL)
	painter.save()
	painter.setPen(QPen(palette.color(group, QPalette.ColorRole.Mid), 1))
	painter.setBrush(veil)
	painter.drawRoundedRect(frame, RADIUS, RADIUS)
	painter.setPen(palette.color(group, QPalette.ColorRole.Text))
	x = frame.center().x() - text_size(text, base)[0] / 2
	for part, font in runs(text, base):
		advance = QFontMetricsF(font).horizontalAdvance(part)
		painter.setFont(font)
		place = QRectF(x, frame.top(), advance, frame.height())
		painter.drawText(place, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, part)
		x += advance
	painter.restore()


class Cartouche(QWidget):
	"""Un cartouche seul, hors d'une frise : le temps qui reste à un stream, le décompte du prochain sonore."""

	def __init__(self, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.text = ""
		self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

	def show_text(self, text: str) -> None:
		if text != self.text:
			self.text = text
			self.setAccessibleName(text)
			self.updateGeometry()
			self.update()

	def sizeHint(self) -> QSize:
		width, height = text_size((self.text) or ("0:00"), self.font())
		return QSize(int(width + 2 * MARGIN + 4), int(height + MARGIN + 4))

	def minimumSizeHint(self) -> QSize:
		return self.sizeHint()

	def frame(self) -> QRectF | None:
		"""Le fond du cartouche, dans le widget ; None sans texte."""
		return background(self.text, self.font(), QRectF(self.rect()))

	def paintEvent(self, _event: QPaintEvent) -> None:
		with QPainter(self) as painter:
			painter.setRenderHint(QPainter.RenderHint.Antialiasing)
			paint(painter, self.text, self.font(), QRectF(self.rect()), self.palette())
