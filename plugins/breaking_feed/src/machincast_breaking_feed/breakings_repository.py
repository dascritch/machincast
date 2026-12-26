"""Port de l'imprévu vers un feed (https://github.com/dascritch/machincast/issues/910).

La fenêtre, dans Machin interface, et la fin des imprévus, dans Machin player, l'ouvrent le temps d'une transaction
(machincast.plugins.repository.Opener), sans connexion. PostgresBreakings (machincast_breaking_feed.breakings_postgres)
le réalise ; la suite de contrat (tests/contrat) vérifie aussi la doublure en mémoire, InMemoryBreakings.
"""

from typing import Protocol

from machincast.shared.grid import Event
from machincast_breaking_feed.breaking import Breaking, Feed


class BreakingsRepository(Protocol):
	"""Les feeds, qu'il ne fait que lire, et les imprévus du plugin, des événements du cœur."""

	def feeds(self) -> list[Feed]:
		"""Tous les feeds, par nom."""
		...

	def grid(self) -> list[Event]:
		"""La grille en vigueur, telle que Machin player la lit."""
		...

	def stream_of(self, feed: Feed) -> int:
		"""Le stream actif qui suit le feed, le plus ancien ; sans lui, un nouveau, actif, titré du nom du feed."""
		...

	def name_taken(self, name: str) -> bool:
		"""Un événement non supprimé porte déjà ce nom interne."""
		...

	def create(self, breaking: Breaking) -> None:
		"""L'imprévu, marqué comme celui du plugin, et sa liste, le stream du feed, créé au besoin."""
		...

	def mark_deleted(self, event: int) -> None:
		"""L'imprévu du plugin, terminé, est supprimé ; rien pour un autre événement, ou un imprévu sans sa marque."""
		...
