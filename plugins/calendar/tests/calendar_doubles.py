"""Les événements d'un scénario du calendrier (https://github.com/dascritch/machincast/issues/911) : en mémoire, c'est
aussi la doublure du port (machincast_calendar.planning_repository) ; en base, les mêmes préparations, en SQL."""

import json
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import replace
from datetime import date, datetime
from typing import Any, Protocol

import psycopg
from machincast_calendar.planning import TypicalBlock
from machincast_calendar.planning_repository import PlanningRepository
from machincast_calendar.settings import Kept, from_stored
from tests.doubles.grid import InMemoryGrid

from machincast import plugins
from machincast.plugins.repository import Unreachable
from machincast.shared.grid import DAYS, Event, substitutions_of
from machincast.shared.public_text import fixed_name


class Scene(Protocol):
	"""Ce qu'un scénario prépare, en mémoire ou en base."""

	def add(self, event: Event, public_name: str | None = None) -> int: ...

	def find(self, name: str) -> int: ...

	def store(self, name: str, properties: Mapping[str, Any]) -> None:
		"""Range ces propriétés dans l'événement."""
		...

	def skip(self, name: str, day: date) -> None: ...


class InMemoryPlanning:
	"""Des événements, par identifiant, et les réglages gardés. Les plugins chargés dans le scénario, l'alternance ou les
	rediffusions, répondent comme pour la vraie grille."""

	def __init__(self) -> None:
		self._events: dict[int, Event] = {}
		self._names: dict[int, str | None] = {}
		self._kept: str | None = None
		self.blocks: list[TypicalBlock] = []
		"""La semaine type, que le cœur arrange : le scénario donne ses blocs."""
		self.reachable = True

	@contextmanager
	def opened(self) -> Iterator[PlanningRepository]:
		"""Le dépôt, comme l'ouvre le cœur (machincast.plugins.repository)."""
		if not self.reachable:
			raise Unreachable("connexion refusée")
		yield self

	# ─── Ce que prépare un scénario ────────────────────────

	def add(self, event: Event, public_name: str | None = None) -> int:
		identifier = len(self._events) + 1
		self._events[identifier] = replace(event, id=identifier)
		self._names[identifier] = public_name
		return identifier

	def find(self, name: str) -> int:
		return {event.name: event.id for event in self._events.values()}[name]

	def store(self, name: str, properties: Mapping[str, Any]) -> None:
		event = self._events[self.find(name)]
		self._events[event.id] = replace(event, properties={**event.properties, **properties})

	def skip(self, name: str, day: date) -> None:
		event = self._events[self.find(name)]
		self._events[event.id] = replace(event, skipped_list=event.skipped_list | {day})

	def delete(self, name: str, instant: datetime) -> None:
		event = self._events[self.find(name)]
		self._events[event.id] = replace(event, deleted_at=instant)

	# ─── Le port ───────────────────────────────────────────

	def grid_with_deleted(self) -> list[Event]:
		substitutions = substitutions_of(plugins.active().points)
		return InMemoryGrid(list(self._events.values()), substitutions).grid_with_deleted()

	def public_names(self) -> dict[int, str | None]:
		return {event: fixed_name(name) for event, name in self._names.items()}

	def typical_week(self, days: Sequence[date]) -> list[TypicalBlock]:
		return [block for block in self.blocks if block.start.date() in days]

	def kept(self) -> Kept:
		if self._kept is None:
			return Kept()
		return from_stored(json.loads(self._kept))

	def keep(self, kept: Kept) -> None:
		self._kept = json.dumps(kept.stored())


class Base:
	"""Les mêmes préparations, dans une base PostgreSQL."""

	def __init__(self, connection: psycopg.Connection[Any]) -> None:
		self.connection = connection

	def add(self, event: Event, public_name: str | None = None) -> int:
		found = self.connection.execute(
			"INSERT INTO events (internal_name, public_name, priority, starts_at, ends_at, recurrence_days, deleted_at,"
			" properties) VALUES (%s, %s, %s, %s, %s, %s::weekday[], %s, %s::jsonb) RETURNING id",
			(
				event.name,
				public_name,
				str(event.priority),
				event.start,
				event.end,
				[DAYS[day] for day in event.days],
				event.deleted_at,
				json.dumps(dict(event.properties), default=dict),
			),
		).fetchone()
		assert found is not None
		return int(found[0])

	def find(self, name: str) -> int:
		found = self.connection.execute("SELECT id FROM events WHERE internal_name = %s", (name,)).fetchone()
		assert found is not None, name
		return int(found[0])

	def store(self, name: str, properties: Mapping[str, Any]) -> None:
		self.connection.execute(
			"UPDATE events SET properties = properties || %s::jsonb WHERE internal_name = %s",
			(json.dumps(dict(properties)), name),
		)

	def skip(self, name: str, day: date) -> None:
		self.connection.execute("INSERT INTO event_skips (event_id, day) VALUES (%s, %s)", (self.find(name), day))
