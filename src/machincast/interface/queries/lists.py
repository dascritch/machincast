"""Requêtes des listes de l'interface, hors de leur recherche (machincast.interface.queries.search)
(https://github.com/dascritch/machincast/issues/442, https://github.com/dascritch/machincast/issues/1009)."""

import psycopg
from psycopg.rows import TupleRow

Connection = psycopg.Connection[TupleRow]

STREAMS_CALLED = (
	"SELECT EXISTS (SELECT 1 FROM sounds s WHERE s.type = 'stream' AND s.deleted_at IS NULL AND (s.id = ANY(%s)"
	" OR s.id IN (SELECT b.sound_id FROM bank_sounds b WHERE b.bank_id = ANY(%s))"
	" OR s.id IN (SELECT q.sound_id FROM sequence_items q WHERE q.sequence_id = ANY(%s))"
	" OR s.id IN (SELECT b.sound_id FROM sequence_items q JOIN bank_sounds b ON b.bank_id = q.bank_id"
	" WHERE q.sequence_id = ANY(%s))))"
)
"""Un stream parmi des sonores, des banques et des séquences, en une requête : les sonores, les banques, et deux fois
les séquences."""


def streams_called(connection: Connection, sounds: list[int], banks: list[int], sequences: list[int]) -> bool:
	"""Un stream parmi ces sonores, dans ces banques, ou dans ces séquences et leurs banques ; dans une transaction."""
	line = connection.execute(STREAMS_CALLED, (sounds, banks, sequences, sequences)).fetchone()
	return (line is not None) and (bool(line[0]))


def recurrences(connection: Connection) -> list[TupleRow]:
	"""Les événements qui reviennent, avec leurs jours."""
	return connection.execute(
		"SELECT id, recurrence_days::text[] FROM events WHERE deleted_at IS NULL AND recurrence_days <> '{}'"
	).fetchall()
