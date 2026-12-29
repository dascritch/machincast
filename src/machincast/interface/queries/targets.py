"""Requêtes de la vue « targets » : ce qu'une action peut viser, une séquence, une banque, un événement ou un feed
(https://github.com/dascritch/machincast/issues/780)."""

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.insertions_repository import Named

Connection = psycopg.Connection[TupleRow]


def named(connection: Connection, kind: str) -> list[Named]:
	"""Les éléments de ce genre, non supprimés, par nom (https://github.com/dascritch/machincast/issues/530)."""
	lines = connection.execute(
		"SELECT id, name FROM targets WHERE kind = %s AND deleted_at IS NULL ORDER BY lower(name), id", (kind,)
	).fetchall()
	return [Named(*line) for line in lines]
