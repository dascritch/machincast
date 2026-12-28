"""Requêtes de l'écran des incidents (https://github.com/dascritch/machincast/issues/442)."""

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.incidents_repository import Cited, CitedSound, LogEntry

Connection = psycopg.Connection[TupleRow]

ENTRIES = (
	"SELECT l.id, l.logged_at, l.level::text, l.kind, l.message, s.id, s.artist, s.title, s.location,"
	" s.stream, b.id, b.internal_name, e.id, e.internal_name FROM log l"
	" LEFT JOIN located_sounds s ON s.id = l.sound_id"
	" LEFT JOIN banks b ON b.id = l.bank_id LEFT JOIN events e ON e.id = l.event_id"
)
WITHOUT_INFORMATION = "WHERE l.level <> 'info'"
"""Les informations sont bien plus nombreuses : ainsi, l'index log_incidents ne lit que les autres."""


def entries(connection: Connection, limit: int, condition: str = "") -> list[LogEntry]:
	"""Les dernières entrées du log, avec le sonore, la banque et l'événement cités ; dans une transaction."""
	lines = connection.execute(f"{ENTRIES} {condition} ORDER BY l.logged_at DESC, l.id DESC LIMIT %s", (limit,))
	return [
		LogEntry(*line[:5], sound=CitedSound(*line[5:10]), bank=Cited(*line[10:12]), event=Cited(*line[12:14]))
		for line in lines
	]
