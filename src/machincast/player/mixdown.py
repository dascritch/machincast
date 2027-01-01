"""Le mixage d'un montage, pour exporter une simulation en son (https://github.com/dascritch/machincast/issues/107,
spec § 5.5).

Chaque sonore est décodé au fil du mixage, son gain et ses effets appliqués, comme dans une voie de l'antenne
(machincast.player.engine) ; son enveloppe de volume est celle que l'antenne lui aurait donnée, et les sonores qui se
superposent s'additionnent. Le mixage avance par blocs d'une seconde : sa mémoire ne dépend pas de la durée exportée.

Un sonore illisible laisse un silence à sa place, et l'export le dit : il ne perd pas le reste.
"""

import logging
from collections import deque
from collections.abc import Callable, Collection
from datetime import datetime, timedelta
from pathlib import Path
from typing import Protocol

import numpy
from numpy.typing import NDArray

from machincast.i18n import _
from machincast.shared.montage import Montage, Segment
from machincast.shared.sound_formats import EXTENSIONS

log = logging.getLogger(__name__)

RATE = 44100
"""Échantillons par seconde de l'export : ceux de la plupart des sonores."""
BLOCK = RATE
"""Échantillons mixés à la fois : une seconde."""

Sound = NDArray[numpy.float32]
"""Un son stéréo : une ligne par échantillon, entre -1 et 1."""


class UnreadableSound(Exception):
	"""Un sonore qui ne se décode pas."""


class ExportFailed(Exception):
	"""L'export ne peut pas se faire : le message dit pourquoi."""


class Reader(Protocol):
	"""Un sonore qui se décode, du début à la fin de sa partie jouée."""

	def read(self, frames: int) -> Sound:
		"""Les échantillons suivants ; moins que demandé, ou aucun, quand le fichier est fini. Lève UnreadableSound."""
		...

	def close(self) -> None: ...


class SoundsPort(Protocol):
	def open(self, segment: Segment) -> Reader:
		"""Lève UnreadableSound."""
		...


class AudioFile(Protocol):
	"""Le fichier qui s'encode."""

	def write(self, sound: Sound) -> None:
		"""Lève ExportFailed."""
		...

	def finish(self) -> None:
		"""Attend que tout soit écrit ; lève ExportFailed."""
		...

	def close(self) -> None: ...


def refusal(destination: Path, banks: Collection[Path]) -> str | None:
	"""Pourquoi l'export ne peut pas aller là ; None s'il le peut. Un fichier sonore n'est jamais remplacé, et un
	répertoire de banque n'est jamais écrit (https://github.com/dascritch/machincast/issues/96)."""
	if destination.suffix.lower() not in EXTENSIONS:
		return _("{path}: the sound of a simulation is exported as {extensions}").format(
			path=destination, extensions=", ".join(EXTENSIONS)
		)
	if destination.exists():
		return _("{path} already exists: MachinCast never replaces a sound file, choose another name").format(
			path=destination
		)
	directory = destination.parent.resolve()
	for bank in banks:
		if directory.is_relative_to(bank.resolve()):
			return _("{path} is in {bank}, the directory of a bank: MachinCast never writes there").format(
				path=destination, bank=bank
			)
	return None


class _Voice:
	"""Un sonore du montage, mixé bloc après bloc."""

	def __init__(self, segment: Segment) -> None:
		self.segment = segment
		self.begin = round(segment.start * RATE)
		self.end = self.begin + round(segment.duration * RATE)
		self.instants, self.volumes = zip(*segment.volumes, strict=True)
		self.reader: Reader | None = None

	def add(self, block: Sound, first: int, sounds: SoundsPort) -> None:
		"""Ajoute au bloc, qui commence à l'échantillon first, ce que ce sonore y fait entendre."""
		low, high = max(self.begin, first), min(self.end, first + len(block))
		if self.reader is None:
			self.reader = sounds.open(self.segment)
		heard = self.reader.read(high - low)
		instants = (numpy.arange(len(heard)) + low - self.begin) / RATE
		volume = numpy.interp(instants, self.instants, self.volumes).astype(numpy.float32)
		block[low - first : low - first + len(heard)] += heard * volume[:, None]

	def close(self) -> None:
		if self.reader is not None:
			self.reader.close()


class Mixdown:
	def __init__(self, montage: Montage, sounds: SoundsPort) -> None:
		self.montage = montage
		self.sounds = sounds
		voices = [_Voice(segment) for segment in montage.segments if segment.path is not None]
		self.waiting = deque(sorted(voices, key=lambda voice: voice.begin))
		self.playing: list[_Voice] = []
		self.unreadable = 0
		"""Les sonores illisibles : leur place, ou ce qu'il en reste, est silencieuse."""

	def into(self, file: AudioFile, progress: Callable[[datetime], None]) -> None:
		"""Mixe tout le montage dans ce fichier. progress reçoit, à chaque bloc, l'instant où le mixage est arrivé."""
		frames = round(self.montage.duration.total_seconds() * RATE)
		try:
			for first in range(0, frames, BLOCK):
				end = min(first + BLOCK, frames)
				file.write(self._block(first, end))
				progress(self.montage.start + timedelta(seconds=end / RATE))
			file.finish()
		finally:
			for voice in self.playing:
				voice.close()

	def _block(self, first: int, end: int) -> Sound:
		block: Sound = numpy.zeros((end - first, 2), dtype=numpy.float32)
		while (self.waiting) and (self.waiting[0].begin < end):
			self.playing.append(self.waiting.popleft())
		for voice in self.playing:
			self._add(voice, block, first)
		for voice in [voice for voice in self.playing if voice.end <= end]:
			voice.close()
			self.playing.remove(voice)
		return numpy.clip(block, -1, 1)

	def _add(self, voice: _Voice, block: Sound, first: int) -> None:
		try:
			voice.add(block, first, self.sounds)
		except UnreadableSound as error:
			self.unreadable += 1
			voice.end = first
			log.warning(
				_("{path}: unreadable, silent in the export: {error}").format(path=voice.segment.path, error=error)
			)
