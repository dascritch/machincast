"""Doublure en mémoire du port de la fiche d'un événement (machincast.interface.events_repository), pour sa suite de
contrat et les scénarios de la fiche (https://github.com/dascritch/machincast/issues/1159).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from machincast.interface.events_repository import DesignatedBy, StoredEvent
from machincast.interface.insertions_repository import Named
from machincast.plugins.repository import Unreachable


class InMemoryEvents:
	def __init__(self) -> None:
		self.events: dict[int, StoredEvent] = {}
		self.deleted: set[int] = set()
		self.streams: dict[str, set[int]] = {"sound": set(), "bank": set(), "sequence": set()}
		"""Les streams, et les banques et les séquences qui en appellent un."""
		self.rescued: dict[int, list[str]] = {}
		"""Les streams, par leur nom, dont chaque événement est le secours."""
		self.error = ""
		"""Ce que répond une base injoignable ; vide, elle répond."""

	def event(self, identifier: int) -> StoredEvent | None:
		self._reach()
		return self.events.get(identifier)

	def fallbacks(self, except_event: int | None) -> list[Named]:
		found = [
			Named(identifier, event.name)
			for identifier, event in self._kept().items()
			if (event.priority == "fallback") and (identifier != except_event)
		]
		return sorted(found, key=lambda fallback: fallback.name)

	def name_taken(self, name: str, identifier: int | None) -> bool:
		return any((event.name == name) and (number != identifier) for number, event in self._kept().items())

	def insert(self, event: StoredEvent) -> int:
		identifier = max(self.events, default=0) + 1
		self.update(identifier, event)
		return identifier

	def update(self, identifier: int, event: StoredEvent) -> None:
		self._reach()
		self.events[identifier] = event

	def calls_stream(self, sounds: list[int], banks: list[int], sequences: list[int]) -> bool:
		self._reach()
		asked = {"sound": sounds, "bank": banks, "sequence": sequences}
		return any(not self.streams[category].isdisjoint(elements) for category, elements in asked.items())

	def designated_by(self, identifier: int) -> DesignatedBy:
		events = [
			event.name for event in self._kept().values() if identifier in (event.end_fallback, event.stream_fallback)
		]
		return DesignatedBy(sorted(events), sorted(self.rescued.get(identifier, [])))

	def _kept(self) -> dict[int, StoredEvent]:
		"""Les événements qui ne sont pas supprimés."""
		self._reach()
		return {identifier: event for identifier, event in self.events.items() if identifier not in self.deleted}

	def _reach(self) -> None:
		if self.error != "":
			raise Unreachable(self.error)
