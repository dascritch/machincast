"""Doublure en mémoire du port de la normalisation du niveau (machincast_loudness_normalization.levels_repository), pour
tester les fiches, la fenêtre et la vérification de Machin indexer sans PostgreSQL
(https://github.com/dascritch/machincast/issues/914)."""

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import replace

from machincast_loudness_normalization.levels_repository import LevelsRepository
from machincast_loudness_normalization.rule import Level, Measure, Own

from machincast.plugins.repository import Unreachable


class InMemoryLevels:
	"""Des sonores mesurés ou non, des streams, et des banques avec leurs sonores."""

	def __init__(self) -> None:
		self.applied: dict[int, float] = {}
		"""Le gain rangé des sonores qui en ont un."""
		self.incidents: list[tuple[str, str, int]] = []
		self._sounds: dict[int, Level] = {}
		self._streams: set[int] = set()
		self._banks: dict[int, tuple[str, Own, list[int]]] = {}

	def add_sound(self, level: Level) -> int:
		sound = len(self._sounds) + 1
		self._sounds[sound] = level
		return sound

	def add_stream(self) -> int:
		stream = self.add_sound(Level())
		self._streams.add(stream)
		return stream

	def add_bank(self, name: str, own: Own, sounds: list[int]) -> int:
		bank = len(self._banks) + 1
		self._banks[bank] = (name, own, sounds)
		return bank

	def level(self, sound: int) -> Level:
		return self._sounds.get(sound, Level())

	def levels(self, sounds: list[int]) -> dict[int, Level]:
		return {sound: self._sounds[sound] for sound in sounds if sound in self._sounds}

	def is_stream(self, sound: int) -> bool:
		return sound in self._streams

	def measured(self) -> list[int]:
		return [
			sound for sound, level in self._sounds.items() if (level.measured != Measure()) or (sound in self.applied)
		]

	def write_manual(self, sound: int, gain: float) -> None:
		self._sounds[sound] = replace(self._sounds[sound], manual=round(gain, 1))

	def write_applied(self, gains: dict[int, float]) -> None:
		for sound, gain in gains.items():
			self.applied.pop(sound, None)
			if round(gain, 1) != 0:
				self.applied[sound] = round(gain, 1)

	def wait_at_most(self, seconds: float) -> None:
		"""Rien ne tient un sonore en mémoire."""

	def record_incident(self, kind: str, message: str, sound: int) -> None:
		self.incidents.append((kind, message, sound))

	def own(self, bank: int) -> Own:
		if bank not in self._banks:
			return Own()
		return self._banks[bank][1]

	def write_own(self, bank: int, own: Own) -> None:
		name, _own, sounds = self._banks[bank]
		self._banks[bank] = (name, own, sounds)

	def banks_of(self, sound: int) -> list[tuple[str, Own]]:
		found = [(name, own) for name, own, sounds in self._banks.values() if sound in sounds]
		return sorted(found, key=lambda bank: bank[0].lower())

	@contextmanager
	def opened(self) -> Iterator[LevelsRepository]:
		"""Le dépôt, comme l'ouvre le cœur (machincast.plugins.repository)."""
		yield self


@contextmanager
def unreachable() -> Iterator[LevelsRepository]:
	"""Une base qui ne répond pas."""
	raise Unreachable("connexion refusée")
	yield
