"""Adaptateur PostgreSQL du port des émissions en alternance (https://github.com/dascritch/machincast/issues/908) : au rôle
de l'interface, sur la colonne properties des événements, sous la seule clé du plugin.

Il se construit sur la connexion de la fiche, de la liste ou de la fenêtre. Ce qu'un clic demande, hors d'un
enregistrement, a sa propre transaction, que valide sa fermeture ; dans celle d'un enregistrement, elle en fait partie."""

import json
from typing import Any

import psycopg

from machincast.interface import sessions
from machincast.shared.grid import Event
from machincast.shared.grid_postgres import current_grid
from machincast_alternation.rotation import KEY

Connection = psycopg.Connection[Any]
CREATED = (
	"INSERT INTO events (internal_name, public_name, priority, starts_at, ends_at, hide_metadata, end_of_list,"
	" properties)"
	" SELECT %(name)s, %(name)s, 'show', starts_at, ends_at, hide_metadata, end_of_list,"
	" jsonb_strip_nulls(jsonb_build_object('end_fallback_event', properties -> 'end_fallback_event',"
	" 'stream_fallback_event', properties -> 'stream_fallback_event'))"
	" FROM events WHERE id = %(meta)s RETURNING id"
)


class PostgresAlternations:
	def __init__(self, connection: Connection) -> None:
		self._connection = connection
		self._grid = current_grid(connection)

	def event(self, event: int) -> Event | None:
		return self._grid.event(event)

	def grid(self) -> list[Event]:
		return self._grid.grid()

	def alternations(self) -> list[Event]:
		return self._events(
			"SELECT id FROM events WHERE deleted_at IS NULL AND properties ? %s ORDER BY id",
			(KEY,),
		)

	def slots_of(self, show: int) -> list[Event]:
		return self._events(
			"SELECT id FROM events WHERE deleted_at IS NULL"
			" AND properties -> %s -> 'candidates' @> jsonb_build_array(%s::bigint) ORDER BY internal_name, id",
			(KEY, show),
		)

	def _events(self, query: str, parameters: tuple[object, ...]) -> list[Event]:
		"""Les événements dont la requête donne l'identifiant."""
		with self._connection.transaction():
			lines = self._connection.execute(query, parameters).fetchall()
			found = [self.event(int(identifier)) for (identifier,) in lines]
		return [event for event in found if event is not None]

	def candidates(self, event: int | None) -> list[tuple[int, str]]:
		found = self._connection.execute(
			"SELECT id, internal_name FROM events WHERE priority IN ('show', 'special') AND deleted_at IS NULL"
			" AND id IS DISTINCT FROM %s AND NOT COALESCE(properties -> %s ? 'candidates', false)"
			" ORDER BY internal_name, id",
			(event, KEY),
		).fetchall()
		return [(int(identifier), str(name)) for identifier, name in found]

	def write(self, event: int, stored: dict[str, object] | None) -> None:
		if stored is None:
			self._connection.execute("UPDATE events SET properties = properties - %s WHERE id = %s", (KEY, event))
			return
		self._connection.execute(
			"UPDATE events SET properties = properties || jsonb_build_object(%s::text, %s::jsonb) WHERE id = %s",
			(KEY, json.dumps(stored), event),
		)

	def name_taken(self, name: str) -> bool:
		with self._connection.transaction():
			found = self._connection.execute(
				"SELECT 1 FROM events WHERE internal_name = %s AND deleted_at IS NULL", (name,)
			).fetchone()
		return found is not None

	def create(self, name: str, meta: int) -> int:
		found = self._connection.execute(CREATED, {"name": name, "meta": meta}).fetchone()
		assert found is not None
		return int(found[0])

	def skip(self, session: sessions.Session) -> None:
		with self._connection.transaction():
			sessions.skip(self._connection, session)

	def reinstate(self, session: sessions.Session) -> None:
		with self._connection.transaction():
			sessions.reinstate(self._connection, session)

	def schedule(self, session: sessions.Session, name: str) -> int:
		with self._connection.transaction():
			return sessions.schedule(self._connection, session, name)
