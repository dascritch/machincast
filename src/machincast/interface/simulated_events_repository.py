"""Le port de l'onglet Simulation (https://github.com/dascritch/machincast/issues/1159, machincast.interface.simulation).
L'adaptateur est machincast.interface.simulated_events_postgres, la doublure des tests tests.doubles.simulated_events."""

from collections.abc import Sequence
from typing import Protocol

from machincast.interface.kinds_repository import KindsRepository


class SimulatedEventsRepository(KindsRepository, Protocol):
	def events_by_name(self) -> dict[str, int]:
		"""L'identifiant de chaque événement, par son nom interne : un passage simulé ne donne que ce nom
		(https://github.com/dascritch/machincast/issues/858). Lève Unreachable (machincast.plugins.repository) quand la
		base ne répond pas."""
		...

	def sounds_by_location(self, locations: Sequence[str]) -> dict[str, int]:
		"""L'identifiant des sonores de ces emplacements, fichiers et streams, pour filtrer les passages
		(https://github.com/dascritch/machincast/issues/827) ; rien pour un emplacement sans sonore. Lève Unreachable, comme
		events_by_name."""
		...
