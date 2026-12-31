"""Une piste de l'onglet « Enchaînements » : la frise d'un fichier, cadrée sur l'enchaînement
(https://github.com/dascritch/machincast/issues/1006, spec § 8.16).

La frise (machincast.interface.timeline) montre tout le fichier, et mesure sa forme d'onde de loin. La piste n'en montre que
quelques secondes, le même temps que l'autre piste : sa forme d'onde vient du son décodé, au point près.
"""

from dataclasses import dataclass, replace
from functools import lru_cache
from typing import cast

from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath
from PySide6.QtWidgets import QWidget

from machincast.interface import wave_tint
from machincast.interface.timeline import Drawing, Timeline, draw_chunk
from machincast.interface.transition_rules import EMPTY, Excerpt, measured, spectrum
from machincast.interface.wave_tint import WaveTint

HEIGHT = 110
"""Points de la piste en hauteur."""
OUTSIDE_OPACITY = 40
"""Opacité, sur 255, du voile posé sur ce que l'antenne ne joue pas."""


@dataclass(frozen=True)
class View:
	"""Ce que montre la piste, en secondes du fichier ; avant 0 ou après la durée, il n'y a pas de fichier."""

	start: float = 0.0
	end: float = 1.0
	played: tuple[float, float] = (0.0, 1.0)
	"""Ce que l'antenne en joue."""


def _drawn(
	excerpt: Excerpt, view: View, size: tuple[int, int], ratio: float, colour: int, tint: WaveTint | None
) -> QImage:
	"""La forme d'onde de cette partie d'un extrait, de la couleur qu'un plugin lui donne, comme les autres frises."""
	width, height = size
	peaks, means = measured(excerpt, view.start, view.end, width)
	bands: list[tuple[float, ...]] = []
	if tint is not None:
		bands = spectrum(excerpt, view.start, view.end, width, tint.bands)
	drawing = Drawing(
		peaks=peaks,
		means=means,
		bands=bands,
		tint=tint,
		step=1.0,
		extent=width,
		width=width,
		height=height,
		ratio=ratio,
		colour=QColor.fromRgba(colour),
		first=0,
	)
	drawn = draw_chunk(drawing)
	if drawn.failed:
		drawn = draw_chunk(replace(drawing, tint=None))
	return cast(QImage, drawn.image)


class Lane(Timeline):
	def __init__(self, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.view = View()
		self.excerpt = EMPTY
		self.tint: WaveTint | None = None
		self._draw = lru_cache(maxsize=1)(_drawn)
		"""Le dernier dessin, gardé tant que la tête de lecture seule se déplace."""
		self.setMinimumHeight(HEIGHT)

	def frame(self, view: View) -> None:
		self.view = view
		self.update()

	def show_excerpt(self, excerpt: Excerpt) -> None:
		self.excerpt = excerpt
		self.tint = wave_tint.asked()
		self.update()

	def x_to_seconds(self, x: float) -> float:
		return self.view.start + x / max(1, self.width()) * (self.view.end - self.view.start)

	def seconds_to_x(self, value: float) -> float:
		return (value - self.view.start) / (self.view.end - self.view.start) * self.width()

	def _shape_image(self, colour: QColor) -> QImage:
		size = (max(1, self.width()), max(1, self.height()))
		return self._draw(self.excerpt, self.view, size, self.devicePixelRatioF(), colour.rgba(), self.tint)

	def _draw_areas(self, painter: QPainter, colour: QColor) -> None:
		"""Un voile couvre ce qui ne se joue pas : hors du fichier, et ses silences retirés."""
		veil = QColor(colour)
		veil.setAlpha(OUTSIDE_OPACITY)
		start, end = map(self.seconds_to_x, self.view.played)
		shown, played = QPainterPath(), QPainterPath()
		shown.addRect(self.rect())
		played.addRect(start, 0, end - start, self.height())
		painter.fillPath(shown.subtracted(played), veil)
		super()._draw_areas(painter, colour)

	def awaited(self) -> int | None:
		"""Le quadrillage couvre la piste tant que son extrait se décode."""
		if self.excerpt is EMPTY:
			return 0
		return None
