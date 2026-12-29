"""Doublure en mémoire du port de l'état des sonores (machincast.interface.sound_states_repository), pour sa suite de
contrat et les scénarios des fiches (https://github.com/dascritch/machincast/issues/1159).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from datetime import datetime

from machincast.plugins.repository import Unreachable


class InMemorySoundStates:
	def __init__(self) -> None:
		self.stored: dict[int, str] = {}
		"""L'état de chaque sonore."""
		self.streams: set[int] = set()
		"""Parmi eux, les streams : ils ne se vérifient jamais."""
		self.starts: dict[int, datetime] = {}
		"""La date de début de ceux qui en ont une."""
		self.asked: set[int] = set()
		"""Les fichiers dont la vérification complète est demandée."""
		self.error = ""
		"""Ce que répond une base injoignable ; vide, elle répond."""

	def ask_recheck(self, sounds: list[int]) -> list[int]:
		self._reach()
		files = set(sounds) - self.streams
		found = sorted(sound for sound in files if self.stored.get(sound) in ("disabled", "expired"))
		self.asked |= set(found)
		return found

	def later_among(self, sounds: list[int], instant: datetime) -> list[int]:
		enabled = self._can_be_enabled(sounds)
		later = [sound for sound in enabled if self._later(sound, instant)]
		if len(later) == len(enabled):
			return []
		return sorted(later)

	def enable(self, sounds: list[int], instant: datetime) -> list[int]:
		asked = self.ask_recheck(sounds)
		for sound in self._can_be_enabled(sounds):
			self.stored[sound] = "active"
			if self._later(sound, instant):
				self.starts[sound] = instant
		return asked

	def wait(self, sounds: list[int], instant: datetime) -> list[int]:
		asked = self.ask_recheck(sounds)
		for sound in self._can_be_enabled(sounds):
			self.stored[sound] = "active"
			if self._later(sound, instant):
				self.stored[sound] = "scheduled"
		return asked

	def disable(self, sounds: list[int]) -> None:
		self._reach()
		self.stored |= {sound: "disabled" for sound in sounds if self.stored[sound] != "preview"}

	def _can_be_enabled(self, sounds: list[int]) -> list[int]:
		self._reach()
		return [sound for sound in sounds if self.stored[sound] in ("scheduled", "active", "disabled", "expired")]

	def _later(self, sound: int, instant: datetime) -> bool:
		return self.starts.get(sound, instant) > instant

	def _reach(self) -> None:
		if self.error != "":
			raise Unreachable(self.error)
