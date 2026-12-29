"""Le port de l'onglet Simulation (https://github.com/dascritch/machincast/issues/1159, machincast.interface.simulation).
L'adaptateur est machincast.interface.simulated_events_postgres, la doublure des tests tests.doubles.simulated_events."""

from typing import Protocol

from machincast.interface.kinds_repository import KindsRepository


class SimulatedEventsRepository(KindsRepository, Protocol):
	def events_by_name(self) -> dict[str, int]:
		"""L'identifiant de chaque événement, par son nom interne : un passage simulé ne donne que ce nom
		(https://github.com/dascritch/machincast/issues/858). Lève Unreachable (machincast.plugins.repository) quand la
		base ne répond pas."""
		...
