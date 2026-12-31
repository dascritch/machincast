"""L'enchaînement de deux sonores : où ils se placent l'un par rapport à l'autre, et le son que l'antenne en donne
(https://github.com/dascritch/machincast/issues/1006, spec § 8.16).

Les règles sont celles de Machin player (machincast.shared.fades) : rien ne se règle ici, la place des deux sonores ne
vient que de leurs fondus. Les instants sont en secondes, sur un axe commun aux deux : 0 est celui où l'entrant démarre.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import timedelta

import numpy
from numpy.lib.stride_tricks import sliding_window_view
from numpy.typing import NDArray

from machincast.listening.level_reading import Reading
from machincast.shared.fades import Placement, entry_fade, envelope, overlay, sequencing

RATE = 48000
"""Échantillons par seconde du mélange."""
TONE_LEVEL = 10 ** (-18 / 20)
"""La crête d'un son de référence : -18 dBFS, le niveau d'alignement d'une radio."""

METERED = 0.05
"""Secondes de son que mesure un VU-mètre : le temps entre deux relèves de la lecture."""
SILENT = 1e-6
"""Le niveau d'un silence, -120 dB : son logarithme existe."""

SPECTRUM_FRAMES = 768
"""Échantillons dont se mesure le spectre d'une colonne : ceux de l'élément « spectrum » des autres frises
(machincast.interface.wave_gstreamer), pour que les mêmes sons y prennent les mêmes couleurs."""
SPECTRUM_FLOOR = 1e-9
"""La puissance sous laquelle il ne mesure rien, -90 dB."""

Sound = NDArray[numpy.float32]
"""Un son stéréo : une ligne par échantillon, une colonne par canal."""


@dataclass(frozen=True, eq=False)
class Excerpt:
	"""Un extrait décodé d'un sonore."""

	samples: Sound
	start: float
	"""L'instant de son premier échantillon dans le fichier, en secondes."""

	def read(self, start: float, frames: int) -> Sound:
		"""Ce nombre d'échantillons à partir de cet instant du fichier, silencieux hors de l'extrait."""
		first = round((start - self.start) * RATE)
		read = numpy.zeros((frames, 2), dtype=numpy.float32)
		low, high = numpy.clip((first, first + frames), 0, len(self.samples))
		read[low - first : high - first] = self.samples[low:high]
		return read


EMPTY = Excerpt(numpy.zeros((0, 2), dtype=numpy.float32), 0.0)
"""Rien n'est encore décodé."""


def measured(excerpt: Excerpt, start: float, end: float, columns: int) -> tuple[list[float], list[float]]:
	"""La crête et le niveau moyen de chaque colonne d'un dessin qui va de start à end, en secondes du fichier."""
	frames = max(1, round((end - start) * RATE / columns))
	left, right = numpy.abs(excerpt.read(start, frames * columns)).T
	sound = numpy.maximum(left, right).reshape(columns, frames)
	means = numpy.sqrt(numpy.square(sound).mean(axis=1))
	return sound.max(axis=1).tolist(), means.tolist()


def spectrum(
	excerpt: Excerpt, start: float, end: float, columns: int, bands: Sequence[tuple[float, float]]
) -> list[tuple[float, ...]]:
	"""Le niveau de chaque bande de fréquences, en hertz, autour du milieu de chaque colonne du même dessin."""
	frames = max(1, round((end - start) * RATE / columns))
	begin = start + (frames - SPECTRUM_FRAMES) / 2 / RATE
	left, right = excerpt.read(begin, frames * columns + SPECTRUM_FRAMES).T
	windows = sliding_window_view((left + right) / 2, SPECTRUM_FRAMES)[: frames * columns : frames] * numpy.hamming(
		SPECTRUM_FRAMES
	)
	powers = numpy.square(numpy.abs(numpy.fft.rfft(windows, axis=1)) / SPECTRUM_FRAMES) - SPECTRUM_FLOOR
	limits = numpy.searchsorted(numpy.fft.rfftfreq(SPECTRUM_FRAMES, 1 / RATE), bands)
	levels = [numpy.sqrt(powers[:, low:high].clip(0).sum(axis=1)).tolist() for low, high in limits]
	return list(zip(*levels, strict=True))


@dataclass(frozen=True)
class Voice:
	"""Ce que l'antenne joue d'un des deux sonores."""

	origin: float
	"""L'instant de son fichier qui tombe à l'instant 0."""
	start: float
	end: float
	"""Où sa lecture commence et finit."""
	points: tuple[tuple[float, float], ...]
	"""Son volume à ces instants, relié par des droites."""
	gain: float
	"""Le gain de la normalisation du niveau, en facteur."""

	def volume(self, instants: NDArray[numpy.float64]) -> NDArray[numpy.float64]:
		"""Son volume à ces instants, sans son gain ; nul hors de sa lecture."""
		moments, volumes = zip(*self.points, strict=True)
		playing = (instants >= self.start) & (instants < self.end)
		volume: NDArray[numpy.float64] = numpy.interp(instants, moments, volumes) * playing
		return volume

	def heard(self, excerpt: Excerpt, begin: float, frames: int) -> Sound:
		"""Ce qui s'en entend, de cet instant, à son volume et à son gain."""
		volumes = self.volume(begin + numpy.arange(frames) / RATE) * self.gain
		heard: Sound = excerpt.read(self.origin + begin, frames) * volumes[:, None].astype(numpy.float32)
		return heard


@dataclass(frozen=True)
class Transition:
	outgoing: Voice
	incoming: Voice
	overlaps: bool
	"""Les deux sonores s'entendent ensemble : chacun a son fondu. Sinon, ils se jouent bout à bout, à plein volume."""
	begins: float
	"""Le premier des deux fondus commence."""
	ends: float
	"""Le dernier finit."""

	def faders(self, instant: float) -> tuple[float, float, float]:
		"""Le volume du sortant, celui de l'entrant, et le cross-fader : de 0, le sortant seul, à 1, l'entrant seul, au
		milieu quand leurs volumes sont égaux."""
		at = numpy.array([instant])
		outgoing, incoming = float(self.outgoing.volume(at)[0]), float(self.incoming.volume(at)[0])
		return outgoing, incoming, (1 + incoming - outgoing) / 2


@dataclass(frozen=True, eq=False)
class Mix:
	"""Le son de l'enchaînement, et ce que chaque sonore y apporte."""

	outgoing: Sound
	incoming: Sound
	total: Sound

	def readings(self, position: float) -> tuple[Reading, Reading, Reading]:
		"""Ce que montrent les VU-mètres du sortant, du mélange et de l'entrant, à cette position de la lecture."""
		return loudness(self.outgoing, position), loudness(self.total, position), loudness(self.incoming, position)


NOTHING = numpy.zeros((0, 2), dtype=numpy.float32)
NO_MIX = Mix(NOTHING, NOTHING, NOTHING)
"""Rien ne s'écoute."""


def loudness(sound: Sound, position: float) -> Reading:
	"""Le niveau moyen et la crête de chaque canal, en décibels, de ce qui vient de se jouer ; vide hors du son."""
	last = round(position * RATE)
	heard = numpy.abs(sound[max(0, last - round(METERED * RATE)) : last])
	if len(heard) == 0:
		return Reading([], [])
	measures = numpy.stack((numpy.sqrt(numpy.square(heard).mean(axis=0)), heard.max(axis=0)))
	levels, peaks = (20 * numpy.log10(numpy.maximum(measures, SILENT))).tolist()
	return Reading(levels, peaks)


def _voice(placement: Placement, at: float, rise: timedelta, fall: timedelta, gain: float) -> Voice:
	"""Le sonore dont la lecture commence à cet instant, avec cette montée et cette extinction."""
	points = envelope(placement.duration, rise, fall, placement.departure, placement.arrival)
	return Voice(
		origin=placement.start.total_seconds() - at,
		start=at,
		end=at + placement.duration.total_seconds(),
		points=tuple((at + moment.total_seconds(), volume) for moment, volume in points),
		gain=10 ** (gain / 20),
	)


def transition(outgoing: Placement, incoming: Placement, gains: tuple[float, float] = (0.0, 0.0)) -> Transition:
	"""L'enchaînement de ces deux sonores, comme Machin player le joue. gains : ceux du sortant et de l'entrant, en dB."""
	fade, rise = outgoing.output_fade, incoming.entry_fade
	overlaps = overlay(fade, rise)
	# Sans superposition, le sortant ne s'éteint pas : son fondu est multiplié par zéro.
	fade *= overlaps
	# Ce qui reste du sortant quand l'entrant démarre.
	left = (outgoing.duration - sequencing(outgoing.duration, fade, rise)).total_seconds()
	rise = entry_fade(fade, rise)
	return Transition(
		_voice(outgoing, left - outgoing.duration.total_seconds(), outgoing.entry_fade, fade, gains[0]),
		_voice(incoming, 0.0, rise, incoming.output_fade, gains[1]),
		overlaps,
		begins=left - fade.total_seconds(),
		ends=max(left, rise.total_seconds()),
	)


def mixed(played: Transition, before: float, after: float, outgoing: Excerpt, incoming: Excerpt) -> Mix:
	"""Le son de l'enchaînement, de before secondes avant son début à after secondes après sa fin."""
	begin = played.begins - before
	frames = round((played.ends + after - begin) * RATE)
	first, second = played.outgoing.heard(outgoing, begin, frames), played.incoming.heard(incoming, begin, frames)
	return Mix(first, second, first + second)


def tone(frequency: float, start: float, duration: float) -> Excerpt:
	"""L'extrait d'un fichier qui ne contiendrait qu'un son de référence."""
	instants = start + numpy.arange(round(duration * RATE)) / RATE
	wave = TONE_LEVEL * numpy.sin(2 * numpy.pi * frequency * instants)
	return Excerpt(numpy.column_stack((wave, wave)).astype(numpy.float32), start)
