"""Une piste de l'onglet « Enchaînements » : la frise d'un fichier, cadrée sur l'enchaînement
(https://github.com/dascritch/machincast/issues/1006, spec § 8.16).

La frise (machincast.interface.timeline) montre tout le fichier, et mesure sa forme d'onde de loin. La piste n'en montre que
quelques secondes, le même temps que l'autre piste : sa forme d'onde vient du son décodé, au point près.
"""

from dataclasses import dataclass
from functools import lru_cache
from typing import cast

from PySide6.QtCore import Signal
from PySide6.QtGui import QColor, QImage, QMouseEvent, QPainter, QPainterPath
from PySide6.QtWidgets import QWidget

from machincast.interface.timeline import Drawing, Timeline, draw_chunk
from machincast.interface.transition_rules import EMPTY, Excerpt, measured

HEIGHT = 110
"""Points de la piste en hauteur."""
OUTSIDE_OPACITY = 40
"""Opacité, sur 255, du voile posé hors du fichier, avant son début ou après sa fin."""


@dataclass(frozen=True)
class View:
	"""Ce que montre la piste, en secondes du fichier ; avant 0 ou après la durée, il n'y a pas de fichier."""

	start: float = 0.0
	end: float = 1.0


def _drawn(excerpt: Excerpt, view: View, size: tuple[int, int], ratio: float, colour: int) -> QImage:
	"""La forme d'onde de cette partie d'un extrait."""
	width, height = size
	peaks, means = measured(excerpt, view.start, view.end, width)
	drawing = Drawing(
		peaks=peaks,
		means=means,
		bands=[],
		tint=None,
		step=1.0,
		extent=width,
		width=width,
		height=height,
		ratio=ratio,
		colour=QColor.fromRgba(colour),
		first=0,
	)
	return cast(QImage, draw_chunk(drawing).image)


class Lane(Timeline):
	dropped = Signal(str, float)
	"""Un curseur est posé à cette position du fichier. Pendant le glissement, la piste garde son cadre : le suivre
	déplacerait le temps sous la souris."""

	def __init__(self, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.view = View()
		self.excerpt = EMPTY
		self._draw = lru_cache(maxsize=1)(_drawn)
		"""Le dernier dessin, gardé tant que la tête de lecture seule se déplace."""
		self.setMinimumHeight(HEIGHT)

	def frame(self, view: View) -> None:
		self.view = view
		self.update()

	def show_excerpt(self, excerpt: Excerpt) -> None:
		self.excerpt = excerpt
		self.update()

	def mouseReleaseEvent(self, event: QMouseEvent) -> None:
		taken = self._taken_slider
		super().mouseReleaseEvent(event)
		if taken is not None:
			self.dropped.emit(taken, self.sliders[taken])

	def x_to_seconds(self, x: float) -> float:
		return self.view.start + x / max(1, self.width()) * (self.view.end - self.view.start)

	def seconds_to_x(self, value: float) -> float:
		return (value - self.view.start) / (self.view.end - self.view.start) * self.width()

	def _shape_image(self, colour: QColor) -> QImage:
		size = (max(1, self.width()), max(1, self.height()))
		return self._draw(self.excerpt, self.view, size, self.devicePixelRatioF(), colour.rgba())

	def _draw_areas(self, painter: QPainter, colour: QColor) -> None:
		"""Un voile couvre ce qui n'est pas dans le fichier, avant et après lui."""
		veil = QColor(colour)
		veil.setAlpha(OUTSIDE_OPACITY)
		start, end = self.seconds_to_x(0), self.seconds_to_x(self.extent())
		shown, file = QPainterPath(), QPainterPath()
		shown.addRect(self.rect())
		file.addRect(start, 0, end - start, self.height())
		painter.fillPath(shown.subtracted(file), veil)
		super()._draw_areas(painter, colour)

	def awaited(self) -> int | None:
		"""Le quadrillage couvre la piste tant que son extrait se décode."""
		if self.excerpt is EMPTY:
			return 0
		return None
