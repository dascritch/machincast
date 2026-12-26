"""Port des rediffusions, dans Machin interface (https://github.com/dascritch/machincast/issues/917).

La section de la fiche d'un événement et l'onglet Événements reçoivent un RerunsRepository, jamais une connexion.
PostgresReruns (machincast_rerun.reruns_postgres) le réalise ; la suite de contrat (tests/contrat) vérifie aussi la
doublure en mémoire, InMemoryReruns.
"""

from datetime import datetime
from typing import Protocol

from machincast.shared.grid import Event
from machincast_rerun.replay import Planned, Rerun


class RerunsRepository(Protocol):
	"""Les événements de la grille, qu'il ne fait que lire, et ceux des rediffusions."""

	def event(self, event: int) -> Event | None:
		"""L'événement tel qu'enregistré, même supprimé ; None s'il n'est pas en base."""
		...

	def grid(self) -> list[Event]:
		"""La grille en vigueur, telle que Machin player la lit."""
		...

	def reruns(self, source: int) -> list[Event]:
		"""Les rediffusions non supprimées de cet événement, par identifiant."""
		...

	def all_reruns(self) -> list[tuple[int, Rerun, str | None]]:
		"""Chaque rediffusion valide non supprimée : son identifiant, ses réglages, et le nom interne de sa source, None si
		elle n'est plus en base ; par identifiant."""
		...

	def name_taken(self, name: str, event: int | None) -> bool:
		"""Un autre événement, non supprimé, porte ce nom interne."""
		...

	def create(self, planned: Planned) -> int:
		"""Une rediffusion, sans liste ni nom public : son identifiant."""
		...

	def update(self, event: int, planned: Planned) -> None:
		"""Une rediffusion qui suit sa source, et sa ligne dans la fiche de la source."""
		...

	def delete(self, event: int, instant: datetime) -> None:
		"""La rediffusion est supprimée à cet instant, comme depuis l'interface."""
		...
