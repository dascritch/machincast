"""Adaptateur PostgreSQL du port de la grille (https://github.com/dascritch/machincast/issues/1014).

Il lit les lignes, en fait des événements, et leur applique les substitutions des plugins, par les fonctions pures de
machincast.shared.grid.
"""

from collections.abc import Iterable, Mapping
from datetime import date, datetime

import psycopg
from psycopg.rows import TupleRow

from machincast import plugins
from machincast.conversion import integer_or_none
from machincast.plugins.points import Points
from machincast.shared import queries
from machincast.shared.grid import DAYS, NEVER, Event, Priority, slots, spaced, substitute, substitutions_of

Connection = psycopg.Connection[TupleRow]


class PostgresGrid:
	"""Adaptateur PostgreSQL pour GridRepository. Chaque lecture ferme sa transaction."""

	def __init__(self, connection: Connection, points: Points | None) -> None:
		"""points : ceux où les plugins répondent leurs substitutions, demandées à chaque lecture ; un plugin chargé en
		cours de route compte donc aussitôt. Sans valeur par défaut : une alternance oubliée jouerait la mauvaise
		émission, sans erreur."""
		self.connection = connection
		self.points = points

	def grid(self) -> list[Event]:
		return substitute(self.own_events(), substitutions_of(self.points))

	def grid_with_deleted(self) -> list[Event]:
		with self.connection.transaction():
			lines = queries.grid_events(self.connection, deleted_list=True)
		return substitute(self._events(lines), substitutions_of(self.points))

	def coming_grid(self, since: datetime) -> list[Event]:
		with self.connection.transaction():
			lines = queries.grid_events(self.connection, deleted_list=False, since=since)
		return substitute(self._events(lines), substitutions_of(self.points))

	def own_events(self) -> list[Event]:
		with self.connection.transaction():
			lines = queries.grid_events(self.connection, deleted_list=False)
		return self._events(lines)

	def slots(self) -> dict[int, tuple[int, ...]]:
		return slots(self.own_events(), substitutions_of(self.points))

	def event(self, event_id: int) -> Event | None:
		with self.connection.transaction():
			lines = queries.event(self.connection, event_id)
		return next(iter(self._events(lines)), None)

	def _events(self, lines: Iterable[TupleRow]) -> list[Event]:
		return spaced([_event(line) for line in lines], substitutions_of(self.points))


def current_grid(connection: Connection) -> PostgresGrid:
	"""La grille avec les substitutions des plugins du binaire, pour un plugin, qui n'a encore qu'une connexion
	(https://github.com/dascritch/machincast/issues/925). Provisoire : un nouveau code reçoit un GridRepository."""
	return PostgresGrid(connection, plugins.active().points)


def _event(line: TupleRow) -> Event:
	"""L'événement d'une ligne de queries.EVENT_COLUMNS."""
	(
		identifier,
		name,
		priority,
		start,
		end,
		days,
		modified_at,
		deleted_at,
		skipped_list,
		end_of_list,
		end_fallback,
		stream_fallback,
		properties,
	) = line
	return Event(
		id=int(str(identifier)),
		name=str(name),
		priority=Priority(str(priority)),
		start=_moment_or_none(start),
		end=_moment_or_none(end),
		days=frozenset(DAYS.index(str(day)) for day in _listed(days)),
		modified_at=(_moment_or_none(modified_at)) or (NEVER),
		skipped_list=frozenset(day for day in _listed(skipped_list) if isinstance(day, date)),
		deleted_at=_moment_or_none(deleted_at),
		end_of_list=str(end_of_list),
		end_fallback=integer_or_none(end_fallback),
		stream_fallback=integer_or_none(stream_fallback),
		properties=_mapping(properties),
	)


def _moment_or_none(value: object) -> datetime | None:
	if isinstance(value, datetime):
		return value
	return None


def _listed(value: object) -> list[object]:
	if isinstance(value, list):
		return value
	return []


def _mapping(value: object) -> Mapping[str, object]:
	if isinstance(value, dict):
		return value
	return {}
