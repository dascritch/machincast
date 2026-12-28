"""Requête de l'écran des incidents (https://github.com/dascritch/machincast/issues/442)."""

import psycopg
from psycopg.rows import TupleRow

Connection = psycopg.Connection[TupleRow]


def log_lines(connection: Connection, limit: int, *, information: bool) -> list[TupleRow]:
	"""Les dernières lignes du log, chacune par son identifiant, avec le sonore, la banque et l'événement cités ; dans une
	transaction. Sans les informations, bien plus nombreuses, l'index log_incidents ne lit que les autres."""
	condition = "WHERE l.level <> 'info'"
	if information:
		condition = ""
	return connection.execute(
		"SELECT l.id, l.logged_at, l.level::text, l.kind, l.message, s.id, s.artist, s.title, s.location,"
		" s.stream, b.id, b.internal_name, e.id, e.internal_name FROM log l"
		" LEFT JOIN located_sounds s ON s.id = l.sound_id"
		" LEFT JOIN banks b ON b.id = l.bank_id LEFT JOIN events e ON e.id = l.event_id"
		f" {condition} ORDER BY l.logged_at DESC, l.id DESC LIMIT %s",
		(limit,),
	).fetchall()
