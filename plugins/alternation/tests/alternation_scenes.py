"""Les événements d'un scénario des émissions en alternance, en mémoire ou dans la base de test : les mêmes étapes les
préparent et les relisent (https://github.com/dascritch/machincast/issues/908)."""

import json
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any, Protocol

import psycopg
from alternation_doubles import InMemoryAlternations
from machincast_alternation.alternations_postgres import PostgresAlternations
from machincast_alternation.alternations_repository import AlternationsRepository
from tests.database_fixtures import sample_database_parameters

from machincast.database import Role, open_connection
from machincast.shared import grid

Connection = psycopg.Connection[tuple[object, ...]]


@dataclass(frozen=True)
class Dates:
	"""Les dates d'un événement, et ses jours de récurrence, 0 pour lundi."""

	start: datetime | None
	end: datetime | None
	days: frozenset[int]


class Scene(Protocol):
	@property
	def repository(self) -> AlternationsRepository:
		"""Le dépôt que reçoit le plugin."""
		...

	@property
	def seen(self) -> AlternationsRepository:
		"""Le dépôt du scénario : dans la base de test, sur une autre connexion, il ne voit que ce qui est validé."""
		...

	def writing(self) -> Any:
		"""L'enregistrement d'une fiche : sa transaction, au rôle de l'interface."""
		...

	def add(self, name: str, priority: str, dates: Dates) -> None: ...

	def find(self, name: str) -> int | None: ...

	def move(self, name: str, dates: Dates) -> None: ...

	def delete(self, name: str, instant: datetime) -> None: ...

	def skip(self, name: str, day: date) -> None: ...

	def store(self, name: str, properties: dict[str, Any]) -> None: ...


def identifier(scene: Scene, name: str) -> int:
	found = scene.find(name)
	assert found is not None, name
	return found


def event(scene: Scene, name: str) -> grid.Event:
	found = scene.seen.event(identifier(scene, name))
	assert found is not None, name
	return found


def own_properties(scene: Scene, name: str) -> dict[str, Any]:
	"""Une copie des propriétés de l'événement, modifiable, comme les donne la base."""
	found: dict[str, Any] = json.loads(json.dumps(dict(event(scene, name).properties), default=dict))
	return found


def update(scene: Scene, name: str, path: list[str], value: object) -> None:
	"""Range cette valeur à cet endroit des propriétés de l'événement."""
	properties = own_properties(scene, name)
	place: Any = properties
	for key in path[:-1]:
		place = place[key]
	place[path[-1]] = value
	scene.store(name, properties)


class MemoryScene:
	def __init__(self) -> None:
		self.repository = InMemoryAlternations()
		self.seen = self.repository

	@contextmanager
	def writing(self) -> Iterator[None]:
		yield

	def add(self, name: str, priority: str, dates: Dates) -> None:
		self.repository.add(
			grid.Event(0, name, grid.Priority(priority), dates.start, dates.end, dates.days, grid.NEVER)
		)

	def find(self, name: str) -> int | None:
		return {found.name: found.id for found in self.repository.events.values()}.get(name)

	def move(self, name: str, dates: Dates) -> None:
		self.repository.change(identifier(self, name), start=dates.start, end=dates.end, days=dates.days)

	def delete(self, name: str, instant: datetime) -> None:
		self.repository.change(identifier(self, name), deleted_at=instant)

	def skip(self, name: str, day: date) -> None:
		found = event(self, name)
		self.repository.change(found.id, skipped_list=found.skipped_list | {day})

	def store(self, name: str, properties: dict[str, Any]) -> None:
		self.repository.change(identifier(self, name), properties=properties)


class BaseScene:
	"""La base de test : le scénario la prépare par « owner », le plugin y va au rôle machincast_interface."""

	def __init__(self, owner: Connection) -> None:
		self.owner = owner
		self.connection = open_connection(*sample_database_parameters(), Role.INTERFACE)
		self.repository = PostgresAlternations(self.connection)
		self.seen = PostgresAlternations(owner)

	def writing(self) -> Any:
		return self.connection.transaction()

	def add(self, name: str, priority: str, dates: Dates) -> None:
		self.owner.execute(
			"INSERT INTO events (internal_name, priority, starts_at, ends_at, recurrence_days)"
			" VALUES (%s, %s, %s, %s, %s::weekday[])",
			(name, priority, dates.start, dates.end, _named(dates.days)),
		)

	def find(self, name: str) -> int | None:
		found = self.owner.execute("SELECT id FROM events WHERE internal_name = %s", (name,)).fetchone()
		if found is None:
			return None
		return int(str(found[0]))

	def move(self, name: str, dates: Dates) -> None:
		self.owner.execute(
			"UPDATE events SET starts_at = %s, ends_at = %s, recurrence_days = %s::weekday[] WHERE internal_name = %s",
			(dates.start, dates.end, _named(dates.days), name),
		)

	def delete(self, name: str, instant: datetime) -> None:
		self.owner.execute("UPDATE events SET deleted_at = %s WHERE internal_name = %s", (instant, name))

	def skip(self, name: str, day: date) -> None:
		self.owner.execute("INSERT INTO event_skips (event_id, day) VALUES (%s, %s)", (identifier(self, name), day))

	def store(self, name: str, properties: dict[str, Any]) -> None:
		self.owner.execute(
			"UPDATE events SET properties = %s::jsonb WHERE internal_name = %s", (json.dumps(properties), name)
		)


def _named(days: frozenset[int]) -> list[str]:
	return [grid.DAYS[day] for day in sorted(days)]
