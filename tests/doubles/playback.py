"""Doublure en mémoire du port de la lecture en pré-écoute (machincast.interface.playback_port), sans GStreamer
(https://github.com/dascritch/machincast/issues/1015).

Le temps n'y avance pas : le test déplace la lecture, et y met les nouvelles qu'elle donnera.
"""

from collections import deque
from collections.abc import Sequence
from pathlib import Path

from machincast.configuration import Audio
from machincast.interface.playback_port import Destination, Format, News, PlaybackFailure
from machincast.interface.transition_rules import RATE, Sound
from machincast.shared.feed_access import Authentication
from machincast.unavailable import INPUT_NOT_FOUND, Unavailable, check
from tests.doubles.levels import SOUND

MONO = Format(44_100, 1)


class InMemoryPlayback:
	"""Une lecture que le test commande."""

	def __init__(self, sound: str, destination: Destination, duration: float | None, *, silent: bool) -> None:
		self.sound = sound
		"""Le chemin, l'adresse ou le périphérique joué."""
		self.destination = destination
		self.state = "ouverte"
		self.silent = silent
		"""La lecture ne reçoit aucun son, comme un lecteur bloqué."""
		self.head = 0.0
		self.volume = 1.0
		self.arriving: deque[News] = deque([SOUND, MONO])
		self.failure: PlaybackFailure | None = None
		self._duration = duration

	def play(self) -> None:
		self.state = "en lecture"

	def pause(self) -> None:
		self.state = "en pause"

	def close(self) -> None:
		self.state = "fermée"

	def seek(self, position: float) -> bool:
		if not self.started():
			return False
		self.head = position
		return True

	def set_volume(self, volume: float) -> None:
		self.volume = volume

	def read(self) -> News | None:
		if self.failure is not None:
			raise self.failure
		if (not self.started()) or (not self.arriving):
			return None
		return self.arriving.popleft()

	def started(self) -> bool:
		return (self.state in ("en lecture", "en pause")) and (not self.silent)

	def position(self) -> float | None:
		if not self.started():
			return None
		return self.head

	def duration(self) -> float | None:
		if not self.started():
			return None
		return self._duration

	def filling(self) -> float | None:
		return 1.0


class InMemoryPlaybacks:
	"""Adaptateur en mémoire pour PlaybackPort : il garde les lectures ouvertes, dans l'ordre."""

	def __init__(self, inputs: Sequence[str] | None = None) -> None:
		"""inputs : les entrées que le poste voit ; None, toutes."""
		self.inputs = inputs
		self.opened: list[InMemoryPlayback] = []
		self.duration = 1.0
		"""La durée de tout fichier, en secondes."""
		self.silent_openings = 0
		"""Les prochaines lectures qui ne recevront aucun son."""

	def file(self, path: Path, destination: Destination) -> InMemoryPlayback:
		return self._open(str(path), destination, self.duration)

	def stream(
		self, address: str, destination: Destination, *, buffer: float, authentication: Authentication | None
	) -> InMemoryPlayback:
		return self._open(address, destination, None)

	def sound(self, sound: Sound, destination: Destination) -> InMemoryPlayback:
		return self._open("son calculé", destination, len(sound) / RATE)

	def on_air(self, audio: Audio, destination: Destination) -> InMemoryPlayback:
		check(audio)
		return self._open("antenne", destination, None)

	def input(self, audio: Audio, device: str, destination: Destination) -> InMemoryPlayback:
		if (self.inputs is not None) and (device not in self.inputs):
			raise Unavailable(INPUT_NOT_FOUND)
		return self._open(device, destination, None)

	def _open(self, sound: str, destination: Destination, duration: float | None) -> InMemoryPlayback:
		playback = InMemoryPlayback(sound, destination, duration, silent=self.silent_openings > 0)
		self.silent_openings = max(0, self.silent_openings - 1)
		self.opened.append(playback)
		return playback
