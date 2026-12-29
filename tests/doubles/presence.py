"""Doublure en mémoire du port de ce que la base a déjà (machincast.interface.presence_repository), pour sa suite de
contrat (https://github.com/dascritch/machincast/issues/1159).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from machincast.interface.presence_repository import EventPresence
from machincast.plugins.repository import Unreachable


class InMemoryPresence:
	def __init__(self) -> None:
		self.bounded: list[bool] = []
		"""Un événement par valeur : borné dans le temps, ou non."""
		self.feed_count = 0
		self.account_count = 0
		self.error = ""
		"""Ce que répond une base injoignable ; vide, elle répond."""

	def events(self) -> EventPresence:
		self._reach()
		return EventPresence(exist=self.bounded != [], bounded=any(self.bounded))

	def feeds(self) -> bool:
		self._reach()
		return self.feed_count > 0

	def accounts(self) -> bool:
		self._reach()
		return self.account_count > 0

	def _reach(self) -> None:
		if self.error != "":
			raise Unreachable(self.error)
