"""Requêtes de l'onglet Airplay (machincast.interface.airplay, https://github.com/dascritch/machincast/issues/583)."""

from datetime import datetime

import psycopg
from psycopg.rows import TupleRow

Connection = psycopg.Connection[TupleRow]


def plays(
	connection: Connection, since: datetime | None, count: int | None, until: datetime | None = None
) -> list[TupleRow]:
	"""Les passages commencés depuis cet instant, et jusqu'à until s'il est donné, ou les derniers, du plus récent au plus ancien, count au plus, avec
	leur événement, celui qui leur prête son nom s'il y en a un, leur séquence et leur banque."""
	return connection.execute(
		"SELECT d.started_at, d.ended_at, d.played_duration, d.without_incident, d.artist, d.title,"
		" e.internal_name, q.internal_name, b.internal_name, d.sound_id, e.id, q.id, b.id, d.location,"
		" COALESCE(NULLIF(e.public_name, ''), NULLIF(q.public_name, ''), NULLIF(b.public_name, '')),"
		" e.hide_metadata, q.hide_metadata, b.hide_metadata, s.hide_metadata"
		" FROM airplay d"
		" LEFT JOIN events e ON e.id = COALESCE(d.lender_event_id, d.event_id)"
		" LEFT JOIN sequences q ON q.id = d.sequence_id"
		" LEFT JOIN banks b ON b.id = d.bank_id"
		" LEFT JOIN sounds s ON s.id = d.sound_id"
		" WHERE (%s::timestamptz IS NULL OR d.started_at >= %s::timestamptz)"
		" AND (%s::timestamptz IS NULL OR d.started_at <= %s::timestamptz)"
		" ORDER BY d.started_at DESC, d.id DESC LIMIT %s",
		(since, since, until, until, count),
	).fetchall()


def last_player_start(connection: Connection) -> TupleRow | None:
	"""Le dernier lancement de Machin player, sa ligne « start » du log
	(https://github.com/dascritch/machincast/issues/674)."""
	return connection.execute(
		"SELECT max(logged_at) FROM log WHERE kind = 'start' AND starts_with(message, 'Machin_player ')"
	).fetchone()
