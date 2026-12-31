"""Requêtes sur la place que prend la base (https://github.com/dascritch/machincast/issues/828)."""

import psycopg
from psycopg.rows import TupleRow

Connection = psycopg.Connection[TupleRow]


def database_size(connection: Connection) -> int:
	"""Les octets de la base, index compris : un peu plus, d'habitude, que sa sauvegarde."""
	found = connection.execute("SELECT pg_database_size(current_database())").fetchone()
	assert found is not None
	return int(found[0])
