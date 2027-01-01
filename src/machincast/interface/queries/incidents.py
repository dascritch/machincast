"""Requêtes de l'écran des incidents (https://github.com/dascritch/machincast/issues/442)."""

from collections.abc import Sequence

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.filters import Filter
from machincast.interface.incidents_repository import Cited, CitedSound, LogEntry
from machincast.interface.queries.filtering import conditions, values

Connection = psycopg.Connection[TupleRow]

ENTRIES = (
	"SELECT l.id, l.logged_at, l.level::text, l.kind, l.message, s.id, s.artist, s.title, s.location,"
	" s.stream, b.id, b.internal_name, e.id, e.internal_name FROM log l"
	" LEFT JOIN located_sounds s ON s.id = l.sound_id"
	" LEFT JOIN banks b ON b.id = l.bank_id LEFT JOIN events e ON e.id = l.event_id"
)
WITHOUT_INFORMATION = "l.level <> 'info'"
"""Les informations sont bien plus nombreuses : ainsi, l'index log_incidents ne lit que les autres."""
FILTERED = {
	"level": "l.level::text",
	"kind": "l.kind",
	"message": "l.message",
	"bank": "b.internal_name",
	"event": "e.internal_name",
}
"""Ce que compare chaque filtre de l'écran (https://github.com/dascritch/machincast/issues/827)."""


def entries(connection: Connection, limit: int, filters: Sequence[Filter], condition: str = "true") -> list[LogEntry]:
	"""Les dernières entrées du log qui répondent aux filtres, avec le sonore, la banque et l'événement cités ; dans une
	transaction."""
	lines = connection.execute(
		f"{ENTRIES} WHERE {condition}{conditions(filters, FILTERED)} ORDER BY l.logged_at DESC, l.id DESC LIMIT %s",
		(*values(filters), limit),
	)
	return [
		LogEntry._make((*line[:5], CitedSound(*line[5:10]), Cited(*line[10:12]), Cited(*line[12:14]))) for line in lines
	]
