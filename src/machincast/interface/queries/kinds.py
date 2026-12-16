"""Requêtes des genres d'éléments que l'interface montre (https://github.com/dascritch/machincast/issues/898)."""

import psycopg
from psycopg.rows import TupleRow

Connection = psycopg.Connection[TupleRow]


def counts(connection: Connection) -> tuple[int, int, int]:
	"""Les nombres d'événements, de séquences et de banques non supprimés."""
	with connection.transaction():
		found = connection.execute(
			"SELECT (SELECT count(*) FROM events WHERE deleted_at IS NULL),"
			" (SELECT count(*) FROM sequences WHERE deleted_at IS NULL),"
			" (SELECT count(*) FROM banks WHERE deleted_at IS NULL)"
		).fetchone()
	assert found is not None
	return int(found[0]), int(found[1]), int(found[2])
