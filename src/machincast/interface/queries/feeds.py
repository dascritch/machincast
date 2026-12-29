"""Requêtes de la fiche d'un feed (https://github.com/dascritch/machincast/issues/442)."""

from datetime import timedelta
from typing import Any

import psycopg
from psycopg.rows import TupleRow, args_row, scalar_row
from psycopg.types.json import Jsonb

from machincast.devices import INPUT_ADDRESS
from machincast.interface.cuts_repository import FeedStream
from machincast.interface.insertions_repository import Named

Connection = psycopg.Connection[TupleRow]


def exist(connection: Connection) -> bool:
	"""Un feed au moins est en base (https://github.com/dascritch/machincast/issues/374) ; dans une
	transaction."""
	line = connection.execute("SELECT EXISTS (SELECT 1 FROM feeds)").fetchone()
	assert line is not None
	return bool(line[0])


def read_feed(connection: Connection, feed: int) -> TupleRow | None:
	"""Nom, adresse, mémoire tampon et propriétés du feed ; None s'il est absent."""
	return connection.execute(
		"SELECT name, url, buffer_duration, properties FROM feeds WHERE id = %s", (feed,)
	).fetchone()


def properties(connection: Connection, feed: int) -> dict[str, Any]:
	"""Les propriétés du feed, l'authentification de son flux comprise
	(https://github.com/dascritch/machincast/issues/804) ; vides s'il est absent."""
	rows = connection.cursor(row_factory=scalar_row)
	return (rows.execute("SELECT properties FROM feeds WHERE id = %s", (feed,)).fetchone()) or ({})


def write_properties(connection: Connection, feed: int, written: dict[str, Any]) -> None:
	connection.execute("UPDATE feeds SET properties = %s WHERE id = %s", (Jsonb(written), feed))


def streams(connection: Connection, feed: int) -> list[Named]:
	"""Les streams qui suivent le feed, par titre, ou, sans titre, par l'adresse du feed."""
	rows = connection.cursor(row_factory=args_row(Named))
	return rows.execute(
		"SELECT s.id, COALESCE(s.title, f.url) FROM sounds s JOIN feeds f ON f.id = s.feed_id"
		" WHERE f.id = %s AND s.deleted_at IS NULL ORDER BY 2, 1",
		(feed,),
	).fetchall()


def name_taken(connection: Connection, name: str, identifier: int | None) -> bool:
	"""Un autre feed porte ce nom."""
	taken = connection.execute(
		"SELECT 1 FROM feeds WHERE name = %s AND id IS DISTINCT FROM %s", (name, identifier)
	).fetchone()
	return taken is not None


def insert(connection: Connection, name: str, url: str, buffer: timedelta) -> int:
	created = connection.execute(
		"INSERT INTO feeds (name, url, buffer_duration) VALUES (%s, %s, %s) RETURNING id", (name, url, buffer)
	).fetchone()
	assert created is not None
	return int(str(created[0]))


def update(connection: Connection, identifier: int, name: str, url: str, buffer: timedelta) -> None:
	connection.execute(
		"UPDATE feeds SET name = %s, url = %s, buffer_duration = %s WHERE id = %s",
		(name, url, buffer, identifier),
	)


def stream(connection: Connection, feed: int) -> FeedStream:
	"""Le stream qui suit le feed, un actif d'abord, le plus ancien."""
	line = connection.execute(
		"SELECT id, state = 'active' FROM sounds WHERE feed_id = %s AND type = 'stream' AND deleted_at IS NULL"
		" ORDER BY state = 'active' DESC, id LIMIT 1",
		(feed,),
	).fetchone()
	if line is None:
		return FeedStream()
	return FeedStream(*line)


# ─── Les feeds d'entrée audio (https://github.com/dascritch/machincast/issues/623) ───
# Leur adresse est « input: » suivi du périphérique de l'entrée (machincast.devices.INPUT_ADDRESS).


def input_feeds(connection: Connection) -> dict[str, int]:
	"""Les feeds d'entrée audio, chacun par son périphérique."""
	return dict(
		connection.execute(
			"SELECT substr(url, length(%s) + 1), id FROM feeds WHERE starts_with(url, %s) ORDER BY id",
			(INPUT_ADDRESS, INPUT_ADDRESS),
		).fetchall()
	)


def insert_input(connection: Connection, name: str, device: str) -> None:
	"""Le feed d'une entrée audio, à son adresse, et un stream actif qui le suit, du nom de l'entrée."""
	connection.execute(
		"WITH feed AS (INSERT INTO feeds (name, url) VALUES (%s, %s) RETURNING id, name)"
		" INSERT INTO sounds (type, feed_id, title, state) SELECT 'stream', id, name, 'active' FROM feed",
		(name, INPUT_ADDRESS + device),
	)


def give_name(connection: Connection, identifier: int, name: str) -> None:
	"""Sans rien écrire s'il porte déjà ce nom."""
	connection.execute("UPDATE feeds SET name = %s WHERE id = %s AND name <> %s", (name, identifier, name))
