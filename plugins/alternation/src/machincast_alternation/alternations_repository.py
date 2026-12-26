"""Port des émissions en alternance, dans Machin interface (https://github.com/dascritch/machincast/issues/908).

La section de la fiche d'un événement, l'onglet Événements et « Vérifier la grille… » reçoivent un
AlternationsRepository, jamais une connexion. PostgresAlternations (machincast_alternation.alternations_postgres) le
réalise ; la suite de contrat (tests/contrat) vérifie aussi la doublure en mémoire, InMemoryAlternations.
"""

from typing import Protocol

from machincast.interface.sessions import Session
from machincast.shared.grid import Event


class AlternationsRepository(Protocol):
	"""Les événements de la grille, ce que le plugin range dans chacun, et leurs sessions."""

	def event(self, event: int) -> Event | None:
		"""L'événement tel qu'enregistré, même supprimé ; None s'il n'est pas en base."""
		...

	def grid(self) -> list[Event]:
		"""La grille en vigueur, telle que Machin player la lit."""
		...

	def alternations(self) -> list[Event]:
		"""Les événements non supprimés où le plugin range quelque chose, un créneau en alternance ou un rythme
		(https://github.com/dascritch/machincast/issues/661), par identifiant."""
		...

	def slots_of(self, show: int) -> list[Event]:
		"""Les créneaux en alternance, non supprimés, qui font jouer cette émission, par nom."""
		...

	def candidates(self, event: int | None) -> list[tuple[int, str]]:
		"""Les émissions et spéciaux, non supprimés, qui peuvent jouer le créneau, par nom : tous, sauf l'événement
		lui-même et les créneaux en alternance, qui en font déjà jouer d'autres
		(https://github.com/dascritch/machincast/issues/661)."""
		...

	def write(self, event: int, stored: dict[str, object] | None) -> None:
		"""Range l'alternance ou le rythme de l'événement, ou le retire (None), sans toucher à ses autres propriétés."""
		...

	def name_taken(self, name: str) -> bool:
		"""Un événement, non supprimé, porte ce nom interne."""
		...

	def create(self, name: str, meta: int) -> int:
		"""Une émission sur le créneau de l'événement méta, aux dates de sa première occurrence, sans jour de
		récurrence : hors grille dès qu'elle est dans son alternance, enregistrée dans la même transaction. Son nom est
		aussi son nom public ; elle hérite de l'événement méta, tel que sa fiche vient de l'écrire, son masquage
		(« Artiste et titre »), sa fin de liste et ses secours, de fin de liste et de stream tombé. Son identifiant."""
		...

	def skip(self, session: Session) -> None:
		"""La session ne joue pas."""
		...

	def reinstate(self, session: Session) -> None:
		"""La session joue de nouveau."""
		...

	def schedule(self, session: Session, name: str) -> int:
		"""Fait jouer la session, une semaine où son événement ne joue pas : une copie ponctuelle de son événement, de ce
		nom ; son identifiant."""
		...
