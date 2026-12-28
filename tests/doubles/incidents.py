"""Doublure en mémoire du port de l'écran des incidents (machincast.interface.incidents_repository), pour sa suite de
contrat et les scénarios de l'écran (https://github.com/dascritch/machincast/issues/1159).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from machincast.interface.incidents_repository import LogEntry
from tests.doubles.kinds import InMemoryKinds


class InMemoryIncidents(InMemoryKinds):
	def __init__(self) -> None:
		super().__init__()
		self.log: list[LogEntry] = []
		self.readings = 0
		"""Combien de fois le log a été demandé, base injoignable comprise."""

	def latest_entries(self, limit: int) -> list[LogEntry]:
		self.readings += 1
		self.reach()
		return sorted(self.log, key=lambda entry: (entry.logged_at, entry.identifier), reverse=True)[:limit]

	def latest_incidents(self, limit: int) -> list[LogEntry]:
		return [entry for entry in self.latest_entries(len(self.log)) if entry.level != "info"][:limit]
