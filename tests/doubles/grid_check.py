"""Doublure en mémoire du port de la fenêtre « Vérifier la grille » (machincast.interface.grid_check_repository), pour sa
suite de contrat et les scénarios de la fenêtre (https://github.com/dascritch/machincast/issues/1159).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date

from machincast.interface.grid_check_repository import CancelledSession
from machincast.plugins.repository import Unreachable


class InMemoryGridCheck:
	def __init__(self) -> None:
		self.cancelled: list[CancelledSession] = []
		self.error = ""
		"""Ce que répond une base injoignable ; vide, elle répond."""

	def cancelled_sessions(self, since: date) -> list[CancelledSession]:
		self._reach()
		found = [session for session in self.cancelled if session.day >= since]
		return sorted(found, key=lambda session: (session.day, session.event))

	def reinstate(self, session: CancelledSession) -> None:
		self._reach()
		self.cancelled = [known for known in self.cancelled if known != session]

	@contextmanager
	def together(self) -> Iterator[None]:
		self._reach()
		before = list(self.cancelled)
		try:
			yield
		except BaseException:
			self.cancelled = before
			raise

	def _reach(self) -> None:
		if self.error != "":
			raise Unreachable(self.error)
