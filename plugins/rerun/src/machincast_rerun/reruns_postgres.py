"""Adaptateur PostgreSQL du port des rediffusions (https://github.com/dascritch/machincast/issues/917) : au rôle de
l'interface, sur les événements, la colonne properties sous la seule clé du plugin."""

import json
from datetime import datetime
from typing import Any

import psycopg

from machincast.shared.grid import DAYS, Event
from machincast.shared.grid_postgres import current_grid
from machincast_rerun.replay import KEY, Planned, Rerun, read

Connection = psycopg.Connection[Any]


class PostgresReruns:
	"""Le dépôt sur une connexion ouverte, dans la transaction de l'appelant : celle de la fiche, ou de la liste."""

	def __init__(self, connection: Connection) -> None:
		self._connection = connection
		self._grid = current_grid(connection)

	def event(self, event: int) -> Event | None:
		return self._grid.event(event)

	def grid(self) -> list[Event]:
		return self._grid.grid()

	def reruns(self, source: int) -> list[Event]:
		found = []
		for (identifier,) in self._connection.execute(
			"SELECT id FROM events WHERE deleted_at IS NULL AND properties -> %s ->> 'source' = %s::text ORDER BY id",
			(KEY, source),
		).fetchall():
			event = self.event(int(identifier))
			if event is not None:
				found.append(event)
		return found

	def all_reruns(self) -> list[tuple[int, Rerun, str | None]]:
		"""Dans sa propre transaction : l'onglet Événements lit hors du fil de l'interface, sur une autre connexion."""
		with self._connection.transaction():
			lines = self._connection.execute(
				"SELECT r.id, r.properties, s.internal_name FROM events r"
				" LEFT JOIN events s ON s.id::text = r.properties -> %s ->> 'source'"
				" WHERE r.deleted_at IS NULL AND r.properties ? %s ORDER BY r.id",
				(KEY, KEY),
			).fetchall()
		found = []
		for identifier, properties, name in lines:
			rerun = read(properties)
			if rerun is not None:
				found.append((int(identifier), rerun, name))
		return found

	def name_taken(self, name: str, event: int | None) -> bool:
		found = self._connection.execute(
			"SELECT 1 FROM events WHERE internal_name = %s AND deleted_at IS NULL AND id IS DISTINCT FROM %s",
			(name, event),
		).fetchone()
		return found is not None

	def create(self, planned: Planned) -> int:
		found = self._connection.execute(
			"INSERT INTO events (internal_name, priority, starts_at, ends_at, recurrence_days, properties)"
			" VALUES (%s, %s, %s, %s, %s::weekday[], jsonb_build_object(%s::text, %s::jsonb)) RETURNING id",
			_values(planned),
		).fetchone()
		assert found is not None
		return int(found[0])

	def update(self, event: int, planned: Planned) -> None:
		"""Sans toucher aux autres propriétés."""
		self._connection.execute(
			"UPDATE events SET internal_name = %s, priority = %s, starts_at = %s, ends_at = %s,"
			" recurrence_days = %s::weekday[], properties = properties || jsonb_build_object(%s::text, %s::jsonb)"
			" WHERE id = %s",
			(*_values(planned), event),
		)

	def delete(self, event: int, instant: datetime) -> None:
		self._connection.execute("UPDATE events SET deleted_at = %s WHERE id = %s", (instant, event))


def _values(planned: Planned) -> tuple[object, ...]:
	days = [DAYS[day] for day in sorted(planned.days)]
	stored = json.dumps(planned.rerun.stored())
	return (planned.name, str(planned.priority), planned.start, planned.end, days, KEY, stored)
