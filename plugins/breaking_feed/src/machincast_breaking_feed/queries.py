"""Les requêtes de l'imprévu vers un feed (https://github.com/dascritch/machincast/issues/473), au rôle
machincast_interface : les feeds, le stream qui suit l'un d'eux, créé au besoin, et l'imprévu créé, un événement du
cœur."""

from datetime import datetime
from typing import Any

import psycopg

Connection = psycopg.Connection[Any]


def feeds(connection: Connection) -> list[tuple[int, str, str, float]]:
	"""Tous les feeds, par nom (https://github.com/dascritch/machincast/issues/725) : identifiant, nom, adresse, et
	mémoire tampon, en secondes."""
	return connection.execute(
		"SELECT id, name, url, extract(epoch FROM buffer_duration)::float FROM feeds ORDER BY name, id"
	).fetchall()


def stream_of(connection: Connection, feed: int, name: str) -> int:
	"""Le stream actif qui suit le feed, le plus ancien ; sans lui, un nouveau, actif, titré du nom du feed, comme à
	l'ajout d'un feed à une liste (machincast.interface.queries.items.create_feed_stream). À appeler dans une
	transaction."""
	found = connection.execute(
		"SELECT id FROM sounds WHERE feed_id = %s AND type = 'stream' AND state = 'active' AND deleted_at IS NULL"
		" ORDER BY id LIMIT 1",
		(feed,),
	).fetchone()
	if found is None:
		found = connection.execute(
			"INSERT INTO sounds (type, feed_id, title, state) VALUES ('stream', %s, %s, 'active') RETURNING id",
			(feed, name),
		).fetchone()
	assert found is not None
	return int(found[0])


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
	feed = connection.execute("SELECT feed_id FROM sounds WHERE id = %s", (stream,)).fetchone()
	assert feed is not None
	# Marqué comme celui du plugin : terminé, il devient effaçable (https://github.com/dascritch/machincast/issues/729).
	found = connection.execute(
		"INSERT INTO events (internal_name, public_name, priority, starts_at, ends_at, properties)"
		" VALUES (%s, %s, 'breaking', %s, %s, jsonb_build_object('breaking_feed', jsonb_build_object('feed', %s::bigint)))"
		" RETURNING id",
		(name, public_name, start, end, feed[0]),
	).fetchone()
	assert found is not None
	event = int(found[0])
	connection.execute("INSERT INTO event_items (event_id, position, sound_id) VALUES (%s, 1, %s)", (event, stream))
	return event


def mark_deleted(connection: Connection, event: int) -> None:
	"""L'imprévu du plugin, terminé, marqué supprimé, au rôle machincast_player ; rien pour un autre événement, ou un
	imprévu sans la marque du plugin (https://github.com/dascritch/machincast/issues/729)."""
	connection.execute(
		"UPDATE events SET deleted_at = clock_timestamp() WHERE id = %s AND priority = 'breaking'"
		" AND properties ? 'breaking_feed' AND deleted_at IS NULL",
		(event,),
	)
