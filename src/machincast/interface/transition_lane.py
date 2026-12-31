"""Une piste de l'onglet « Enchaînements » : la frise d'un fichier, cadrée sur l'enchaînement
(https://github.com/dascritch/machincast/issues/1006, spec § 8.16).

La frise (machincast.interface.timeline) montre tout le fichier, et mesure sa forme d'onde de loin. La piste n'en montre que
quelques secondes, le même temps que l'autre piste : sa forme d'onde vient du son décodé, au point près.
"""

from collections.abc import Mapping
from dataclasses import dataclass, replace
from functools import lru_cache
from typing import Any, cast

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPalette, QPen
from PySide6.QtWidgets import QWidget

from machincast.i18n import _, decimal
from machincast.interface import cartouche, wave_tint
from machincast.interface.timeline import BRACKET_COLOUR, Drawing, Timeline, draw_chunk
from machincast.interface.transition_rules import EMPTY, Excerpt, measured, spectrum
from machincast.interface.wave_tint import WaveTint
from machincast.shared import crossfade_peak

HEIGHT = 110
"""Points de la piste en hauteur."""
OUTSIDE_OPACITY = 40
"""Opacité, sur 255, du voile posé sur ce que l'antenne ne joue pas."""


LEGEND_GAP = 2.0
"""Points entre la pilule du temps qui reste et les bords de la piste."""
LEVEL_WIDTH = 1.5
LEVEL_MARGIN = 6
"""Points autour du nom d'un seuil."""
LEVEL_BACKGROUND = 200
"""Opacité, sur 255, du fond de ce nom : il se lit sur la forme d'onde et les hachures."""


@dataclass(frozen=True)
class View:
	"""Ce que montre la piste, en secondes du fichier ; avant 0 ou après la durée, il n'y a pas de fichier."""

	start: float = 0.0
	end: float = 1.0
	played: tuple[float, float] = (0.0, 1.0)
	"""Ce que l'antenne en joue."""


@dataclass(frozen=True)
class Level:
	"""Un niveau sonore, à montrer à l'échelle de la forme d'onde."""

	name: str
	amplitude: float
	"""De 0, le silence, à 1, la pleine échelle."""


def _level(name: str, shown: float, reached: float) -> Level:
	"""shown : le seuil, en dB ; reached : la crête du fichier qui l'atteint, en dB."""
	return Level(name.format(level=decimal(f"{shown:g}")), min(1.0, 10 ** (reached / 20)))


def global_levels(silence: float, peak_limit: float, properties: Mapping[str, Any]) -> tuple[Level, Level]:
	"""Le seuil de crête, au-dessus duquel un fondu ne recouvre pas le sonore, et le seuil de silence, sous lequel son début
	et sa fin ne se jouent pas (https://github.com/dascritch/machincast/issues/1285). Le premier est celui du sonore, s'il a
	le sien, et se compte après son gain."""
	limit = crossfade_peak.limit(properties, peak_limit)
	peaks = _level(_("Peak limit: {level} dB"), limit, limit - crossfade_peak.gain(properties))
	return peaks, _level(_("Silence threshold: {level} dB"), silence, silence)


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
	def __init__(self, parent: QWidget | None = None, *, entry: bool) -> None:
		"""entry : le sonore entre, ce qui ne se joue pas est à gauche ; il sort, c'est à droite."""
		super().__init__(parent)
		self.entry = entry
		self.view = View()
		self.excerpt = EMPTY
		self.tint: WaveTint | None = None
		self.levels: tuple[Level, ...] = ()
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

	def show_levels(self, levels: tuple[Level, ...]) -> None:
		"""Le premier porte son nom au-dessus de lui, le second au-dessous."""
		self.levels = levels
		self.update()

	def x_to_seconds(self, x: float) -> float:
		return self.view.start + x / max(1, self.width()) * (self.view.end - self.view.start)

	def seconds_to_x(self, value: float) -> float:
		return (value - self.view.start) / (self.view.end - self.view.start) * self.width()

	def legend_area(self) -> QRectF:
		"""Le temps qui reste, hors de la partie jouée : au bord de la piste, sous le nom des seuils."""
		width, height = self.legend_size()
		width, height = width + 2 * cartouche.MARGIN + 2, height + cartouche.MARGIN + 2
		left = {True: LEGEND_GAP, False: self.width() - width - LEGEND_GAP}[self.entry]
		return QRectF(left, self.height() - height - LEGEND_GAP, width, height)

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
		outside = shown.subtracted(played)
		painter.fillPath(outside, veil)
		super()._draw_areas(painter, colour)
		painter.save()
		painter.setClipPath(outside)
		for level, tint, side in zip(
			self.levels, (self.palette().color(QPalette.ColorRole.Link), BRACKET_COLOUR), (-1, 1), strict=False
		):
			self._draw_level(painter, level, tint, side)
		painter.restore()

	def _draw_level(self, painter: QPainter, level: Level, colour: QColor, side: int) -> None:
		"""Deux traits symétriques, comme la forme d'onde, et leur nom aux deux bords de la piste, au-dessus (side -1) ou
		au-dessous (1) d'eux."""
		middle = self.height() / 2
		offset = level.amplitude * (middle - 2)
		painter.setPen(QPen(colour, LEVEL_WIDTH))
		painter.drawLine(QPointF(0, middle - offset), QPointF(self.width(), middle - offset))
		painter.drawLine(QPointF(0, middle + offset), QPointF(self.width(), middle + offset))
		metrics = painter.fontMetrics()
		width, height = metrics.horizontalAdvance(level.name) + 2 * LEVEL_MARGIN, metrics.height()
		top = max(1.0, middle + side * (offset + 1 + height / 2) - height / 2)
		self._name_level(painter, level.name, QRectF(LEVEL_MARGIN, top, width, height))
		self._name_level(painter, level.name, QRectF(self.width() - width - LEVEL_MARGIN, top, width, height))

	def _name_level(self, painter: QPainter, name: str, place: QRectF) -> None:
		background = self.palette().color(QPalette.ColorRole.Base)
		background.setAlpha(LEVEL_BACKGROUND)
		painter.fillRect(place, background)
		painter.drawText(place, Qt.AlignmentFlag.AlignCenter, name)

	def awaited(self) -> int | None:
		"""Le quadrillage couvre la piste tant que son extrait se décode."""
		return {True: 0, False: None}[self.excerpt is EMPTY]
