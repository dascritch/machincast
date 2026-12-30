"""Une piste de l'onglet « Enchaînements » : la frise d'un fichier, cadrée sur l'enchaînement
(https://github.com/dascritch/machincast/issues/1006, spec § 8.16).

La frise (machincast.interface.timeline) montre tout le fichier, et mesure sa forme d'onde de loin. La piste n'en montre que
quelques secondes, le même temps que l'autre piste : sa forme d'onde vient du son décodé, au point près.
"""

from dataclasses import dataclass

from PySide6.QtCore import QRectF, QSizeF
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtWidgets import QWidget

from machincast.interface.timeline import Drawing, Timeline, draw_chunk
from machincast.interface.transition_rules import Excerpt, measured

HEIGHT = 110
"""Points de la piste en hauteur."""
OUTSIDE_OPACITY = 40
"""Opacité, sur 255, du voile posé hors du fichier, avant son début ou après sa fin."""


@dataclass(frozen=True)
class View:
	"""Ce que montre la piste, en secondes du fichier ; avant 0 ou après la durée, il n'y a pas de fichier."""

	start: float = 0.0
	end: float = 1.0


class Lane(Timeline):
	def __init__(self, parent: QWidget | None = None) -> None:
		super().__init__(parent, locked=True)
		self.view = View()
		self.excerpt: Excerpt | None = None
		self.fading = True
		"""Les fondus s'appliquent : sans superposition, l'antenne n'en joue aucun."""
		self._image: tuple[tuple[object, ...], QImage] | None = None
		self.setMinimumHeight(HEIGHT)

	def frame(self, view: View, *, fading: bool) -> None:
		self.view, self.fading = view, fading
		self.update()

	def show_excerpt(self, excerpt: Excerpt | None) -> None:
		self.excerpt = excerpt
		self.update()

	def x_to_seconds(self, x: float) -> float:
		return self.view.start + x / max(1, self.width()) * (self.view.end - self.view.start)

	def seconds_to_x(self, value: float) -> float:
		return (value - self.view.start) / (self.view.end - self.view.start) * self.width()

	def _shape_image(self, colour: QColor) -> QImage | None:
		"""La forme d'onde de l'extrait, redessinée quand elle change, pas à chaque déplacement de la tête de lecture."""
		if self.excerpt is None:
			return None
		key = (self.excerpt, self.view, self.size(), self.devicePixelRatioF(), colour.rgba())
		if (self._image is None) or (self._image[0] != key):
			self._image = (key, self._drawn(self.excerpt, colour))
		return self._image[1]

	def _drawn(self, excerpt: Excerpt, colour: QColor) -> QImage:
		width = max(1, self.width())
		peaks, means = measured(excerpt, self.view.start, self.view.end, width)
		drawing = Drawing(
			peaks=peaks,
			means=means,
			bands=[],
			tint=None,
			step=1.0,
			extent=width,
			width=width,
			height=max(1, self.height()),
			ratio=self.devicePixelRatioF(),
			colour=QColor(colour),
			first=0,
		)
		image = draw_chunk(drawing).image
		assert image is not None
		veil = QColor(colour)
		veil.setAlpha(OUTSIDE_OPACITY)
		with QPainter(image) as painter:
			for outside in self._outside():
				painter.fillRect(outside, veil)
		return image

	def _outside(self) -> tuple[QRectF, QRectF]:
		"""La place de ce qui n'est pas dans le fichier, avant et après lui ; vide s'il n'y a rien."""
		size = QSizeF(self.size())
		before = QRectF(0, 0, max(0.0, self.seconds_to_x(0)), size.height())
		after = QRectF(min(size.width(), self.seconds_to_x(self.extent())), 0, size.width(), size.height())
		return before, after.intersected(QRectF(0, 0, size.width(), size.height()))

	def _draw_fades(self, painter: QPainter, colour: QColor) -> None:
		if self.fading:
			super()._draw_fades(painter, colour)

	def awaited(self) -> int | None:
		"""Le quadrillage couvre la piste tant que son extrait se décode."""
		if self.excerpt is None:
			return 0
		return None
