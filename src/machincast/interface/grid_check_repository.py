"""Le port de la fenêtre « Vérifier la grille » (https://github.com/dascritch/machincast/issues/1159,
machincast.interface.grid_check). L'adaptateur est machincast.interface.grid_check_postgres, la doublure des tests
tests.doubles.grid_check. La grille elle-même vient de machincast.shared.grid_repository."""

from contextlib import AbstractContextManager
from dataclasses import dataclass
from datetime import date
from typing import Protocol


@dataclass(frozen=True)
class CancelledSession:
	"""La session d'un événement, annulée ce jour-là."""

	event: int
	day: date


class GridCheckRepository(Protocol):
	"""Chaque opération lève Unreachable (machincast.plugins.repository) quand la base ne répond pas."""

	def cancelled_sessions(self, since: date) -> list[CancelledSession]:
		"""Les sessions annulées à partir de ce jour, par jour puis par événement."""
		...

	def reinstate(self, session: CancelledSession) -> None:
		"""La session n'est plus annulée ; elle l'était peut-être déjà plus."""
		...

	def together(self) -> AbstractContextManager[None]:
		"""Ce qui se lit et se retire dedans l'est tout ensemble : une erreur annule tout. Le dépôt d'un plugin, construit
		sur la même connexion, en fait partie."""
		...
