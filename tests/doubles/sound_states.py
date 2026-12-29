"""Doublure en mémoire du port de l'état des sonores (machincast.interface.sound_states_repository), pour sa suite de
contrat et les scénarios des fiches (https://github.com/dascritch/machincast/issues/1159).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from dataclasses import dataclass
from datetime import datetime

from machincast.interface.sound_states_repository import Enabled
from machincast.plugins.repository import Unreachable


@dataclass(frozen=True)
class Before:
	"""Ce qu'était un sonore, avant l'activation de cet instant."""

	instant: datetime
	state: str
	start: datetime | None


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
		self.before: dict[int, Before] = {}
		"""Ce qu'étaient les sonores activés, pour tests.doubles.enablings."""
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

	def enable(self, sounds: list[int], instant: datetime) -> Enabled:
		asked = self.ask_recheck(sounds)
		changed = [sound for sound in self._can_be_enabled(sounds) if self.stored[sound] != "active"]
		later = [sound for sound in self._can_be_enabled(sounds) if self._later(sound, instant)]
		self._remember({*changed, *later}, instant)
		self.stored |= dict.fromkeys(changed, "active")
		self.starts |= dict.fromkeys(later, instant)
		return Enabled(len(changed), asked)

	def wait(self, sounds: list[int], instant: datetime) -> list[int]:
		asked = self.ask_recheck(sounds)
		changed = [sound for sound in self._can_be_enabled(sounds) if self.stored[sound] != "scheduled"]
		self._remember(set(changed), instant)
		for sound in changed:
			self.stored[sound] = "active"
			if self._later(sound, instant):
				self.stored[sound] = "scheduled"
		return asked

	def disable(self, sounds: list[int]) -> int:
		self._reach()
		changed = [sound for sound in sounds if self.stored[sound] not in ("preview", "disabled")]
		self.stored |= dict.fromkeys(changed, "disabled")
		return len(changed)

	def faulty(self, sounds: list[int]) -> int:
		self._reach()
		return len([sound for sound in sounds if self.stored[sound] in ("corrupt", "unsupported", "missing")])

	def _remember(self, sounds: set[int], instant: datetime) -> None:
		self.before |= {sound: Before(instant, self.stored[sound], self.starts.get(sound)) for sound in sounds}

	def _can_be_enabled(self, sounds: list[int]) -> list[int]:
		self._reach()
		return [sound for sound in sounds if self.stored[sound] in ("scheduled", "active", "disabled", "expired")]

	def _later(self, sound: int, instant: datetime) -> bool:
		return self.starts.get(sound, instant) > instant

	def _reach(self) -> None:
		if self.error != "":
			raise Unreachable(self.error)
