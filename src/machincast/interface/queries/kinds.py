"""Requêtes des genres d'éléments que l'interface montre (https://github.com/dascritch/machincast/issues/898)."""

import psycopg
from psycopg.rows import TupleRow

Connection = psycopg.Connection[TupleRow]


def counts(connection: Connection) -> tuple[int, int, int]:
	"""Les nombres d'événements, de séquences et de banques non supprimés."""
	with connection.transaction():
		events, sequences, banks = connection.execute(
			"SELECT count(*) FILTER (WHERE kind = 'event'), count(*) FILTER (WHERE kind = 'sequence'),"
			" count(*) FILTER (WHERE kind = 'bank') FROM targets WHERE deleted_at IS NULL"
		).fetchall()[0]
	return int(events), int(sequences), int(banks)
