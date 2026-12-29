"""Doublure en mémoire du port des activations qui s'annulent (machincast.interface.enablings_repository), pour sa suite de
contrat (https://github.com/dascritch/machincast/issues/1159). Elle relit ce que garde celle de l'état des sonores.

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from machincast.interface.enablings_repository import Enabling
from machincast.plugins.repository import Unreachable
from tests.doubles.sound_states import Before, InMemorySoundStates


class InMemoryEnablings:
	def __init__(self, states: InMemorySoundStates) -> None:
		self.states = states

	def enabling(self, sound: int) -> Enabling | None:
		kept = self._kept()
		if sound not in kept:
			return None
		instant = kept[sound].instant
		return Enabling(instant, sorted(other for other, before in kept.items() if before.instant == instant))

	def undo(self, sounds: list[int]) -> int:
		kept = {sound: before for sound, before in self._kept().items() if sound in sounds}
		for sound, before in kept.items():
			del self.states.before[sound]
			self.states.stored[sound] = before.state
			self.states.starts.pop(sound, None)
			if before.start is not None:
				self.states.starts[sound] = before.start
		return len(kept)

	def _kept(self) -> dict[int, Before]:
		"""Les sonores activés, et toujours actifs ou programmés."""
		if self.states.error != "":
			raise Unreachable(self.states.error)
		stored = self.states.stored
		return {
			sound: before for sound, before in self.states.before.items() if stored[sound] in ("active", "scheduled")
		}
