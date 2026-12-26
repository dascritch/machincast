"""Port du calendrier (https://github.com/dascritch/machincast/issues/911).

La fenêtre du plugin l'ouvre le temps d'une transaction (machincast.plugins.repository.Opener), sans connexion.
PostgresPlanning (machincast_calendar.planning_postgres) le réalise ; la suite de contrat (tests/contrat) vérifie aussi la
doublure en mémoire, InMemoryPlanning.
"""

from collections.abc import Mapping, Sequence
from datetime import date
from typing import Protocol

from machincast.shared.grid import Event
from machincast_calendar.planning import TypicalBlock
from machincast_calendar.settings import Kept


class PlanningRepository(Protocol):
	"""La grille, qu'il ne fait que lire, et les réglages du dernier export."""

	def grid_with_deleted(self) -> list[Event]:
		"""La grille, avec ce qu'y font les plugins, et les événements supprimés, pour leurs sessions d'avant."""
		...

	def public_names(self) -> Mapping[int, str | None]:
		"""Le nom public de chaque événement, None sans lui."""
		...

	def typical_week(self, days: Sequence[date]) -> list[TypicalBlock]:
		"""La semaine type de l'interface, sur ces jours."""
		...

	def kept(self) -> Kept:
		"""Les réglages gardés, ou ceux par défaut."""
		...

	def keep(self, kept: Kept) -> None:
		"""Garde les réglages de cet export, ou seulement le refus de les garder."""
		...
