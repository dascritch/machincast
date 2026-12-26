"""Port du station ID régulier (https://github.com/dascritch/machincast/issues/921).

La case de la fiche d'un événement et la fenêtre du plugin reçoivent un StationRepository, jamais une connexion.
PostgresStation (machincast_timely_station_id.station_postgres) le réalise ; la suite de contrat (tests/contrat) vérifie
aussi la doublure en mémoire, InMemoryStation.
"""

from typing import Protocol


class StationRepository(Protocol):
	"""Le choix de chaque événement, et les banques proposées."""

	def regular(self, event: int) -> bool:
		"""L'événement a-t-il le station ID régulier."""
		...

	def write_regular(self, event: int, *, regular: bool) -> None: ...

	def bank_names(self) -> list[str]:
		"""Les noms internes des banques non supprimées, par nom, sans tenir compte de la casse."""
		...
