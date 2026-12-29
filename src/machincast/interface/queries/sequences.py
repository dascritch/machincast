"""Requêtes de la fiche d'une séquence (https://github.com/dascritch/machincast/issues/442)."""

import psycopg
from psycopg.rows import TupleRow, args_row

from machincast.interface.insertions_repository import Named
from machincast.interface.sequences_repository import StoredSequence

Connection = psycopg.Connection[TupleRow]


def read_sequence(connection: Connection, sequence: int) -> StoredSequence | None:
	rows = connection.cursor(row_factory=args_row(StoredSequence))
	return rows.execute(
		"SELECT internal_name, public_name, hide_metadata FROM sequences WHERE id = %s", (sequence,)
	).fetchone()


def events_calling(connection: Connection, sequence: int) -> list[Named]:
	"""Les événements, non supprimés, dont la liste appelle la séquence, par nom."""
	rows = connection.cursor(row_factory=args_row(Named))
	return rows.execute(
		"SELECT DISTINCT ev.id, ev.internal_name FROM events ev"
		" JOIN event_items ee ON ee.event_id = ev.id"
		" WHERE ee.sequence_id = %s AND ev.deleted_at IS NULL ORDER BY ev.internal_name, ev.id",
		(sequence,),
	).fetchall()


def insert(connection: Connection, sequence: StoredSequence) -> int:
	created = connection.execute(
		"INSERT INTO sequences (internal_name, public_name, hide_metadata) VALUES (%s, %s, %s) RETURNING id",
		(sequence.name, sequence.public_name, sequence.hides),
	).fetchone()
	assert created is not None
	return int(str(created[0]))


def update(connection: Connection, identifier: int, sequence: StoredSequence) -> None:
	connection.execute(
		"UPDATE sequences SET internal_name = %s, public_name = %s, hide_metadata = %s WHERE id = %s",
		(sequence.name, sequence.public_name, sequence.hides, identifier),
	)
