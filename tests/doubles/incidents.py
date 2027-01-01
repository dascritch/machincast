"""Doublure en mémoire du port de l'écran des incidents (machincast.interface.incidents_repository), pour sa suite de
contrat et les scénarios de l'écran (https://github.com/dascritch/machincast/issues/1159).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from collections.abc import Sequence

from machincast.interface.filters import Filter, Sieve
from machincast.interface.incidents_repository import LogEntry
from tests.doubles.kinds import InMemoryKinds


class InMemoryIncidents(InMemoryKinds):
	def __init__(self) -> None:
		super().__init__()
		self.log: list[LogEntry] = []
		self.readings = 0
		"""Combien de fois le log a été demandé, base injoignable comprise."""

	def latest_entries(self, limit: int, filters: Sequence[Filter] = ()) -> list[LogEntry]:
		self.readings += 1
		self.reach()
		sieve = Sieve(tuple(filters))
		found = [entry for entry in self.log if sieve.keeps(_values(entry))]
		return sorted(found, key=lambda entry: (entry.logged_at, entry.identifier), reverse=True)[:limit]

	def latest_incidents(self, limit: int, filters: Sequence[Filter] = ()) -> list[LogEntry]:
		return [entry for entry in self.latest_entries(len(self.log), filters) if entry.level != "info"][:limit]


def _values(entry: LogEntry) -> dict[str, object]:
	return {**entry._asdict(), "bank": entry.bank.name, "event": entry.event.name}
