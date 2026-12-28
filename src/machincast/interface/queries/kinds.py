"""Requêtes des genres d'éléments que l'interface montre (https://github.com/dascritch/machincast/issues/898)."""

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.kinds_repository import Counts

Connection = psycopg.Connection[TupleRow]


def counts(connection: Connection) -> Counts:
	"""Les nombres d'événements, de séquences et de banques non supprimés ; dans une transaction."""
	(line,) = connection.execute(
		"SELECT count(*) FILTER (WHERE kind = 'event'), count(*) FILTER (WHERE kind = 'sequence'),"
		" count(*) FILTER (WHERE kind = 'bank') FROM targets WHERE deleted_at IS NULL"
	).fetchall()
	return Counts(*line)
