"""Port de publication d'antenne (https://github.com/dascritch/machincast/issues/772).

Abstrait les publications externes (page publique, playlist, fichier CSV du jour, annonces).
"""

from datetime import datetime
from typing import Protocol

from machincast.player.airplay_repository import Play


class AirplayPublisherPort(Protocol):
	"""Ce que la diffusion attend pour publier les passages d'antenne."""

	def lend(self, lender: int | None, instant: datetime | None = None) -> None:
		"""Publie l'occurrence qui prête son nom au passage."""
		...

	def started_play(self, play: Play) -> None:
		"""Notifie le démarrage d'un passage."""
		...

	def finished_play(self, play: Play, instant: datetime) -> None:
		"""Notifie la fin d'un passage."""
		...

	def announce(self, kind: str, message: str) -> None:
		"""Annonce un événement dans le journal ou vers l'extérieur."""
		...
