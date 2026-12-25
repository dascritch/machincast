"""Port de la grille des événements, partagé par les binaires (https://github.com/dascritch/machincast/issues/1014).

Qui a besoin de la grille reçoit un GridRepository, jamais une connexion, et en obtient des événements, jamais une ligne
de base. L'adaptateur PostgresGrid (machincast.shared.grid_postgres) le réalise ; la suite de contrat (tests/contrat)
vérifie aussi la doublure en mémoire, InMemoryGrid (tests/doubles/grid.py).

Ce module n'importe ni psycopg ni la base : il se charge seul.
"""

from datetime import datetime
from typing import Protocol

from machincast.shared.grid import Event


class GridRepository(Protocol):
	"""Les événements, dans l'ordre de leurs identifiants. Les substitutions des plugins, qui font jouer un événement par
	un autre (machincast.shared.grid.Substitution), sont appliquées à la grille."""

	def grid(self) -> list[Event]:
		"""La grille en vigueur : sans les événements supprimés, ni ceux de secours."""
		...

	def grid_with_deleted(self) -> list[Event]:
		"""La grille avec ses événements supprimés, pour leurs occurrences d'avant leur suppression : le calendrier
		(https://github.com/dascritch/machincast/issues/269)."""
		...

	def coming_grid(self, since: datetime) -> list[Event]:
		"""La grille, dont l'adaptateur peut écarter ce qui ne compte plus dans le planning après cet instant : une grille
		garde des années d'événements passés (https://github.com/dascritch/machincast/issues/1009)."""
		...

	def own_events(self) -> list[Event]:
		"""Les événements de la grille tels qu'enregistrés : ceux qu'un autre fait jouer compris, sans qu'aucun ne soit
		remplacé (https://github.com/dascritch/machincast/issues/703)."""
		...

	def slots(self) -> dict[int, tuple[int, ...]]:
		"""Les événements que chacun fait jouer dans son créneau, par identifiant du créneau : les émissions d'un créneau
		en alternance (https://github.com/dascritch/machincast/issues/757)."""
		...

	def event(self, event_id: int) -> Event | None:
		"""Un événement tel qu'enregistré, même de secours ou supprimé ; None s'il n'est pas en base."""
		...
