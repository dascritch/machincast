"""Doublure en mémoire du port de publication (machincast.player.publisher), pour les tests de contrat et d'intégration.

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from datetime import datetime

from machincast.player.airplay_repository import Play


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
