"""Doublure en mémoire du port des rediffusions (machincast_rerun.reruns_repository), pour tester la section de la fiche
et l'onglet Événements sans PostgreSQL (https://github.com/dascritch/machincast/issues/917)."""

from collections.abc import Mapping
from dataclasses import replace
from datetime import datetime

from machincast_rerun.replay import KEY, Planned, Rerun, read, substitution

from machincast.shared.grid import NEVER, Event, Priority, substitute


class InMemoryReruns:
	"""Des événements, par identifiant."""

	def __init__(self) -> None:
		self._events: dict[int, Event] = {}

	def add(self, event: Event) -> int:
		"""L'événement, à son propre identifiant, le prochain libre."""
		identifier = len(self._events) + 1
		self._events[identifier] = replace(event, id=identifier)
		return identifier

	def everything(self) -> list[Event]:
		"""Tous les événements, supprimés compris."""
		return list(self._events.values())

	def _kept(self) -> list[Event]:
		return [event for event in self._events.values() if event.deleted_at is None]

	def event(self, event: int) -> Event | None:
		return self._events.get(event)

	def grid(self) -> list[Event]:
		return substitute([event for event in self._kept() if event.priority != Priority.FALLBACK], [substitution()])

	def reruns(self, source: int) -> list[Event]:
		found = []
		for event in self._kept():
			stored = event.properties.get(KEY)
			if (isinstance(stored, Mapping)) and (stored.get("source") == source):
				found.append(event)
		return found

	def all_reruns(self) -> list[tuple[int, Rerun, str | None]]:
		found = []
		for event in self._kept():
			rerun = read(event.properties)
			if rerun is not None:
				name = None
				if rerun.source in self._events:
					name = self._events[rerun.source].name
				found.append((event.id, rerun, name))
		return found

	def name_taken(self, name: str, event: int | None) -> bool:
		return any((other.name == name) and (other.id != event) for other in self._kept())

	def create(self, planned: Planned) -> int:
		return self.add(_written(Event(0, "", Priority.SHOW, None, None, frozenset(), NEVER), planned))

	def update(self, event: int, planned: Planned) -> None:
		self._events[event] = _written(self._events[event], planned)

	def delete(self, event: int, instant: datetime) -> None:
		self._events[event] = replace(self._events[event], deleted_at=instant)


def _written(event: Event, planned: Planned) -> Event:
	return replace(
		event,
		name=planned.name,
		priority=planned.priority,
		start=planned.start,
		end=planned.end,
		days=planned.days,
		properties={**event.properties, KEY: planned.rerun.stored()},
	)
