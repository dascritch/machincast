"""Doublure en mémoire du port de l'onglet Simulation (machincast.interface.simulated_events_repository), pour sa suite de
contrat et les scénarios de l'onglet (https://github.com/dascritch/machincast/issues/1159).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from collections.abc import Sequence

from tests.doubles.kinds import InMemoryKinds


class InMemorySimulatedEvents(InMemoryKinds):
	def __init__(self) -> None:
		super().__init__()
		self.events: dict[str, int] = {}
		self.sounds: dict[str, int] = {}

	def events_by_name(self) -> dict[str, int]:
		self.reach()
		return dict(self.events)

	def sounds_by_location(self, locations: Sequence[str]) -> dict[str, int]:
		self.reach()
		return {location: self.sounds[location] for location in locations if location in self.sounds}
