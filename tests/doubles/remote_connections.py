"""Doublure en mémoire du port des connexions à distance (machincast.interface.remote_connections_repository), pour sa suite
de contrat et les scénarios du bandeau (https://github.com/dascritch/machincast/issues/1159).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from machincast.interface.remote_connections_repository import Pending
from machincast.plugins.repository import Unreachable


class InMemoryRemoteConnections:
	def __init__(self) -> None:
		self.waiting: list[Pending] = []
		"""Les connexions à valider, dans l'ordre où elles sont arrivées."""
		self.error = ""
		"""Ce que répond une base injoignable ; vide, elle répond."""

	def pending(self) -> list[Pending]:
		self._reach()
		return list(self.waiting)

	def accept(self, identifier: int) -> None:
		self._reach()
		self.waiting = [one._replace(accepted=(one.accepted) or (one.identifier == identifier)) for one in self.waiting]

	def refuse(self, identifier: int) -> None:
		self._reach()
		self.waiting = [one for one in self.waiting if one.identifier != identifier]

	def _reach(self) -> None:
		if self.error != "":
			raise Unreachable(self.error)
