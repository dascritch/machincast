"""Adaptateur GStreamer du port du décodage d'une forme d'onde (https://github.com/dascritch/machincast/issues/1015).

Un pipeline à part (uridecodebin, level, fakesink sans synchronisation) décode aussi vite qu'il le peut. Quand des bandes
de fréquences sont demandées, il passe aussi par l'élément « spectrum », par FFT
(https://github.com/dascritch/machincast/issues/807).
"""

import math
import re
from pathlib import Path

import gi

gi.require_version("Gst", "1.0")
from gi.repository import Gst  # noqa: E402

from machincast.i18n import _  # noqa: E402
from machincast.interface import states  # noqa: E402
from machincast.interface.wave_port import (  # noqa: E402
	Arrival,
	Decoding,
	DecodingFailure,
	End,
	FrequencyBands,
	Level,
	Loaded,
	Spectrum,
)

SPECTRUM_RATE = 48000
"""Hertz d'échantillonnage où se mesure le spectre : sa moitié, 24 kHz, couvre toutes les bandes demandées."""
SPECTRUM_BANDS = 385
"""Bandes de l'élément « spectrum » : 384 intervalles de 62,5 Hz sur 24 kHz, le premier centré sur le continu."""
SPECTRUM_THRESHOLD = -90
"""Décibels sous lesquels l'élément « spectrum » ne mesure plus rien : une bande vide en donne autant."""
SPECTRUM_MAGNITUDE = re.compile(r"magnitude=\(float\)\{([^}]*)\}")
"""La liste des magnitudes d'un message « spectrum », dans son texte : PyGObject ne sait pas lire un GstValueList."""


class GStreamerDecoding:
	"""Le décodage d'un fichier par GStreamer."""

	def __init__(self, path: Path, step: float | None, bands: FrequencyBands) -> None:
		description = "uridecodebin name=source ! audioconvert ! level name=niveau ! fakesink sync=false"
		if bands != ():
			# Le niveau reste mesuré avant le rééchantillonnage : ses crêtes et sa moyenne sont celles du fichier.
			description = (
				"uridecodebin name=source ! audioconvert ! level name=niveau ! audioresample"
				f" ! audio/x-raw,rate={SPECTRUM_RATE} ! spectrum name=spectre bands={SPECTRUM_BANDS}"
				f" threshold={SPECTRUM_THRESHOLD} ! fakesink sync=false"
			)
		pipeline = Gst.parse_launch(description)
		assert isinstance(pipeline, Gst.Bin)
		source, level = pipeline.get_by_name("source"), pipeline.get_by_name("niveau")
		assert (source is not None) and (level is not None), _("install gstreamer1.0-plugins-base and -good")
		source.set_property("uri", Gst.filename_to_uri(str(path)))
		self._pipeline, self._level = pipeline, level
		self._spectrum = pipeline.get_by_name("spectre")
		assert (self._spectrum is not None) or (bands == ()), _("install gstreamer1.0-plugins-good")
		self._ranges = _spectrum_ranges(bands)
		"""Les bandes de l'élément « spectrum » de chaque bande demandée, d'après leur fréquence centrale."""
		self._loading = step is None
		"""La durée se lit dans le fichier, à la fin de son préchargement."""
		self._piloted = states.Pilot(pipeline)
		if step is None:
			self._piloted.to(Gst.State.PAUSED)
		else:
			self.measure(step)

	def measure(self, step: float) -> None:
		for element in (self._level, self._spectrum):
			if element is not None:
				element.set_property("interval", round(step * Gst.SECOND))
				element.set_property("post-messages", True)
		self._piloted.to(Gst.State.PLAYING)

	def close(self) -> None:
		self._piloted.switch_off()

	def read(self) -> Arrival | None:
		"""Le prochain message du bus qui dit quelque chose du décodage, les autres laissés."""
		bus = self._pipeline.get_bus()
		assert bus is not None
		while (message := bus.pop()) is not None:
			arrival = self._arrival(message)
			if arrival is not None:
				return arrival
		return None

	def _arrival(self, message: Gst.Message) -> Arrival | None:
		if message.type == Gst.MessageType.ERROR:
			error, _detail = message.parse_error()
			raise DecodingFailure(str(error.message))
		if message.type == Gst.MessageType.EOS:
			return End()
		if (message.type == Gst.MessageType.ASYNC_DONE) and (self._loading) and (message.src == self._pipeline):
			self._loading = False
			return Loaded(self._duration())
		return self._measure_in(message.get_structure())

	def _measure_in(self, structure: Gst.Structure | None) -> Level | Spectrum | None:
		"""La mesure d'un message de « level » ou de « spectrum » ; None pour un autre message."""
		if structure is None:
			return None
		match structure.get_name():
			case "level":
				return _level_of(structure)
			case "spectrum":
				return self._bands(structure)
		return None

	def _duration(self) -> float | None:
		found, nanoseconds = self._pipeline.query_duration(Gst.Format.TIME)
		if (found) and (nanoseconds > 0):
			return float(nanoseconds / Gst.SECOND)
		return None

	def _bands(self, structure: Gst.Structure) -> Spectrum | None:
		"""Le niveau de chaque bande demandée : la racine de la puissance des bandes du spectre qui y tombent, sans celle du
		seuil de mesure, qu'une bande vide donne aussi."""
		found = SPECTRUM_MAGNITUDE.search(structure.to_string())
		if found is None:
			return None
		magnitudes = found.group(1).split(",")
		floor = 10 ** (SPECTRUM_THRESHOLD / 10)
		levels = []
		for inside in self._ranges:
			power = 0.0
			for index in inside:
				power += max(0.0, 10 ** (float(magnitudes[index]) / 10) - floor)
			levels.append(math.sqrt(power))
		return Spectrum(tuple(levels))


def _level_of(structure: Gst.Structure) -> Level | None:
	peaks, means = structure.get_value("peak"), structure.get_value("rms")
	if (not peaks) or (not means):
		return None
	peak = _amplitude(peaks)
	return Level(peak, min(peak, _amplitude(means)))


def _spectrum_ranges(bands: tuple[tuple[float, float], ...]) -> list[list[int]]:
	"""Les bandes de l'élément « spectrum » qui tombent dans chaque bande de fréquences : celles dont la fréquence
	centrale est de la borne basse comprise à la borne haute exclue."""
	width = SPECTRUM_RATE / 2 / (SPECTRUM_BANDS - 1)
	ranges: list[list[int]] = []
	for low, high in bands:
		inside = []
		for index in range(SPECTRUM_BANDS):
			if low <= index * width < high:
				inside.append(index)
		ranges.append(inside)
	return ranges


def _amplitude(levels: object) -> float:
	"""Le canal le plus fort, de 0 à 1 ; un silence numérique donne -inf, ou un niveau très bas."""
	assert isinstance(levels, (list, tuple))
	value_list = []
	for value in levels:
		value_list.append(float(value))
	decibels = max(value_list)
	if not math.isfinite(decibels):
		return 0.0
	return min(1.0, max(0.0, 10 ** (decibels / 20)))


class GStreamerWaves:
	"""Adaptateur GStreamer pour WavePort."""

	def open(self, path: Path, step: float | None, bands: FrequencyBands) -> Decoding:
		Gst.init(None)
		return GStreamerDecoding(path, step, bands)
