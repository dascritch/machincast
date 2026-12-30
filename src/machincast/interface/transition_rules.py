"""L'enchaînement de deux sonores : où ils se placent l'un par rapport à l'autre, et le son que l'antenne en donne
(https://github.com/dascritch/machincast/issues/1006, spec § 8.16).

Les règles sont celles de Machin player (machincast.shared.fades) : rien ne se règle ici, la place des deux sonores ne
vient que de leurs fondus. Les instants sont en secondes, sur un axe commun aux deux : 0 est celui où l'entrant démarre.
"""

from dataclasses import dataclass
from datetime import timedelta

import numpy
from numpy.typing import NDArray

from machincast.shared.fades import NO_CROSSFADE, Placement, entry_fade, envelope, overlay, sequencing

RATE = 48000
"""Échantillons par seconde du mélange."""
TONE_LEVEL = 10 ** (-18 / 20)
"""La crête d'un son de référence : -18 dBFS, le niveau d'alignement d'une radio."""

Sound = NDArray[numpy.float32]
"""Un son stéréo : une ligne par échantillon, une colonne par canal."""


@dataclass(frozen=True, eq=False)
class Excerpt:
	"""Un extrait décodé d'un sonore."""

	samples: Sound
	start: float
	"""L'instant de son premier échantillon dans le fichier, en secondes."""

	def covers(self, start: float, end: float) -> bool:
		"""À un échantillon près : sa fin est arrondie."""
		return (self.start <= start) and (end <= self.start + (len(self.samples) + 1) / RATE)

	def read(self, start: float, frames: int) -> Sound:
		"""Ce nombre d'échantillons à partir de cet instant du fichier, silencieux hors de l'extrait."""
		first = round((start - self.start) * RATE)
		read = numpy.zeros((frames, 2), dtype=numpy.float32)
		low, high = max(0, first), min(len(self.samples), first + frames)
		if low < high:
			read[low - first : high - first] = self.samples[low:high]
		return read


def measured(excerpt: Excerpt, start: float, end: float, columns: int) -> tuple[list[float], list[float]]:
	"""La crête et le niveau moyen de chaque colonne d'un dessin qui va de start à end, en secondes du fichier."""
	frames = max(1, round((end - start) * RATE / columns))
	sound = numpy.abs(excerpt.read(start, frames * columns)).max(axis=1).reshape(columns, frames)
	means = numpy.sqrt(numpy.square(sound).mean(axis=1))
	return sound.max(axis=1).tolist(), means.tolist()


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
	if not overlaps:
		fade = NO_CROSSFADE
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


def mixed(played: Transition, before: float, after: float, outgoing: Excerpt, incoming: Excerpt) -> Sound:
	"""Le son de l'enchaînement, de before secondes avant son début à after secondes après sa fin."""
	begin = played.begins - before
	frames = round((played.ends + after - begin) * RATE)
	return played.outgoing.heard(outgoing, begin, frames) + played.incoming.heard(incoming, begin, frames)


def tone(frequency: float, start: float, duration: float) -> Sound:
	"""Un son de référence, comme un extrait d'un fichier qui ne contiendrait que lui."""
	instants = start + numpy.arange(round(duration * RATE)) / RATE
	wave = TONE_LEVEL * numpy.sin(2 * numpy.pi * frequency * instants)
	return numpy.column_stack((wave, wave)).astype(numpy.float32)
