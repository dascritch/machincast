"""Requêtes de la vue « targets » : ce qu'une action peut viser, une séquence, une banque, un événement ou un feed
(https://github.com/dascritch/machincast/issues/780)."""

import psycopg
from psycopg.rows import TupleRow

Connection = psycopg.Connection[TupleRow]


def named(connection: Connection, kind: str) -> list[TupleRow]:
	"""Les éléments de ce genre, non supprimés, par nom : identifiant et nom
	(https://github.com/dascritch/machincast/issues/530)."""
	return connection.execute(
		"SELECT id, name FROM targets WHERE kind = %s AND deleted_at IS NULL ORDER BY lower(name), id", (kind,)
	).fetchall()
