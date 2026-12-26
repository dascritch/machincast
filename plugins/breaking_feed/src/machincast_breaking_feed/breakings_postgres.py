"""Adaptateur PostgreSQL du port de l'imprévu vers un feed (https://github.com/dascritch/machincast/issues/910) : au
rôle machincast_interface pour la fenêtre, machincast_player pour la fin d'un imprévu."""

from typing import Any

import psycopg

from machincast.shared.grid import Event
from machincast.shared.grid_postgres import current_grid
from machincast_breaking_feed.breaking import KEY, Breaking, Feed

Connection = psycopg.Connection[Any]


class PostgresBreakings:
	"""Le dépôt sur une connexion ouverte, dans la transaction de celui qui l'ouvre."""

	def __init__(self, connection: Connection) -> None:
		self._connection = connection

	def feeds(self) -> list[Feed]:
		found = []
		for identifier, name, address, buffer in self._connection.execute(
			"SELECT id, name, url, extract(epoch FROM buffer_duration)::float FROM feeds ORDER BY name, id"
		).fetchall():
			found.append(Feed(int(identifier), name, address, buffer))
		return found

	def grid(self) -> list[Event]:
		return current_grid(self._connection).grid()

	def stream_of(self, feed: Feed) -> int:
		"""Créé comme à l'ajout d'un feed à une liste (machincast.interface.queries.items.create_feed_stream)."""
		found = self._connection.execute(
			"SELECT id FROM sounds WHERE feed_id = %s AND type = 'stream' AND state = 'active' AND deleted_at IS NULL"
			" ORDER BY id LIMIT 1",
			(feed.id,),
		).fetchone()
		if found is None:
			found = self._connection.execute(
				"INSERT INTO sounds (type, feed_id, title, state) VALUES ('stream', %s, %s, 'active') RETURNING id",
				(feed.id, feed.name),
			).fetchone()
		assert found is not None
		return int(found[0])

	def name_taken(self, name: str) -> bool:
		found = self._connection.execute(
			"SELECT 1 FROM events WHERE internal_name = %s AND deleted_at IS NULL", (name,)
		).fetchone()
		return found is not None

	def create(self, breaking: Breaking) -> None:
		"""Marqué comme celui du plugin : terminé, il devient effaçable
		(https://github.com/dascritch/machincast/issues/729)."""
		stream = self.stream_of(breaking.feed)
		self._connection.execute(
			"WITH created AS (INSERT INTO events (internal_name, public_name, priority, starts_at, ends_at, properties)"
			" VALUES (%s, %s, 'breaking', %s, %s,"
			" jsonb_build_object(%s::text, jsonb_build_object('feed', %s::bigint))) RETURNING id)"
			" INSERT INTO event_items (event_id, position, sound_id) SELECT id, 1, %s FROM created",
			(breaking.name, breaking.public_name, breaking.start, breaking.end, KEY, breaking.feed.id, stream),
		)

	def mark_deleted(self, event: int) -> None:
		"""Au rôle machincast_player, qui n'a, par la migration du plugin, que le droit d'écrire deleted_at."""
		self._connection.execute(
			"UPDATE events SET deleted_at = clock_timestamp() WHERE id = %s AND priority = 'breaking'"
			" AND properties ? %s AND deleted_at IS NULL",
			(event, KEY),
		)
