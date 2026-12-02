"""Les requêtes de l'imprévu vers un feed (https://github.com/dascritch/machincast/issues/473), au rôle
machincast_interface : les feeds qu'un stream actif suit, et l'imprévu créé, un événement du cœur."""

from datetime import datetime
from typing import Any

import psycopg

Connection = psycopg.Connection[Any]


def feeds(connection: Connection) -> list[tuple[int, str, int, str, float]]:
	"""Les feeds qu'un stream actif suit, par nom : identifiant, nom, son stream actif le plus ancien, l'adresse de ce
	stream, et la mémoire tampon du feed, en secondes."""
	return connection.execute(
		"SELECT f.id, f.name, s.id, COALESCE(s.stream_url, f.url), extract(epoch FROM f.buffer_duration)::float"
		" FROM feeds f JOIN LATERAL (SELECT id, stream_url FROM sounds WHERE feed_id = f.id AND type = 'stream'"
		" AND state = 'active' AND deleted_at IS NULL ORDER BY id LIMIT 1) s ON true ORDER BY f.name, f.id"
	).fetchall()


def name_taken(connection: Connection, name: str) -> bool:
	"""Un événement non supprimé porte déjà ce nom interne."""
	found = connection.execute(
		"SELECT 1 FROM events WHERE internal_name = %s AND deleted_at IS NULL", (name,)
	).fetchone()
	return found is not None


def create(
	connection: Connection, names: tuple[str, str | None], start: datetime, end: datetime | None, stream: int
) -> int:
	"""L'imprévu, d'une seule occurrence, son nom interne et son titre public, et sa liste, le stream du feed. À appeler
	dans une transaction."""
	name, public_name = names
	found = connection.execute(
		"INSERT INTO events (internal_name, public_name, priority, starts_at, ends_at)"
		" VALUES (%s, %s, 'breaking', %s, %s) RETURNING id",
		(name, public_name, start, end),
	).fetchone()
	assert found is not None
	event = int(found[0])
	connection.execute("INSERT INTO event_items (event_id, position, sound_id) VALUES (%s, 1, %s)", (event, stream))
	return event
