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
LATEST = "ORDER BY l.logged_at DESC, l.id DESC LIMIT %s"


def latest_entries(connection: Connection, limit: int) -> list[LogEntry]:
	"""Les dernières entrées du log, avec le sonore, la banque et l'événement cités ; dans une transaction."""
	return _read(connection, f"{ENTRIES} {LATEST}", limit)


def latest_incidents(connection: Connection, limit: int) -> list[LogEntry]:
	"""De même, sans les informations : bien plus nombreuses, l'index log_incidents ne les lit pas."""
	return _read(connection, f"{ENTRIES} WHERE l.level <> 'info' {LATEST}", limit)


def _read(connection: Connection, query: str, limit: int) -> list[LogEntry]:
	return [_entry(line) for line in connection.execute(query, (limit,)).fetchall()]


def _entry(line: TupleRow) -> LogEntry:
	"""Sans élément à joindre, toutes ses colonnes sont vides."""
	identifier, logged_at, level, kind, message, *_references = line
	sound, bank, event = None, None, None
	if line[5] is not None:
		sound = CitedSound(*line[5:10])
	if line[10] is not None:
		bank = Cited(*line[10:12])
	if line[12] is not None:
		event = Cited(*line[12:14])
	return LogEntry(identifier, logged_at, level, kind, message, sound, bank, event)
