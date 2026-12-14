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


class InMemoryPublisherStub:
	"""Adaptateur en mémoire conservant les publications pour les tests."""

	def __init__(self) -> None:
		self.lenders: list[tuple[int | None, datetime | None]] = []
		self.started: list[Play] = []
		self.finished: list[tuple[Play, datetime]] = []
		self.announcements: list[tuple[str, str]] = []

	def lend(self, lender: int | None, instant: datetime | None = None) -> None:
		self.lenders.append((lender, instant))

	def started_play(self, play: Play) -> None:
		self.started.append(play)

	def finished_play(self, play: Play, instant: datetime) -> None:
		self.finished.append((play, instant))

	def announce(self, kind: str, message: str) -> None:
		self.announcements.append((kind, message))
