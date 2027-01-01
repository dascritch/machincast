"""Requêtes de l'onglet Airplay (machincast.interface.airplay, https://github.com/dascritch/machincast/issues/583)."""

from datetime import datetime

import psycopg
from psycopg.rows import TupleRow

from machincast.shared.queries import SOUNDS_FORMAT

Connection = psycopg.Connection[TupleRow]


def plays(
	connection: Connection, since: datetime | None, count: int | None, until: datetime | None = None
) -> list[TupleRow]:
	"""Les passages commencés depuis cet instant, et jusqu'à until s'il est donné, ou les derniers, du plus récent au plus ancien, count au plus, avec
	leur événement, celui qui leur prête son nom s'il y en a un, leur séquence et leur banque."""
	return connection.execute(
		"SELECT d.started_at, d.ended_at, d.played_duration, d.without_incident, d.artist, d.title,"
		" d.event, d.sequence, d.bank, d.sound_id, d.named_event_id, d.sequence_id, d.bank_id, d.location,"
		f" e.public_name, q.public_name, b.public_name, {SOUNDS_FORMAT},"
		" d.event_hides, d.sequence_hides, d.bank_hides, s.hide_metadata"
		" FROM named_plays d LEFT JOIN sounds s ON s.id = d.sound_id LEFT JOIN events e ON e.id = d.named_event_id"
		" LEFT JOIN sequences q ON q.id = d.sequence_id LEFT JOIN banks b ON b.id = d.bank_id"
		" WHERE (%s::timestamptz IS NULL OR d.started_at >= %s::timestamptz)"
		" AND (%s::timestamptz IS NULL OR d.started_at <= %s::timestamptz)"
		" ORDER BY d.started_at DESC, d.id DESC LIMIT %s",
		(since, since, until, until, count),
	).fetchall()


def last_player_start(connection: Connection) -> datetime | None:
	"""Le dernier lancement de Machin player, sa ligne « start » du log ; None s'il n'en a pas noté
	(https://github.com/dascritch/machincast/issues/674)."""
	line = connection.execute(
		"SELECT max(logged_at) FROM log WHERE kind = 'start' AND starts_with(message, 'Machin_player ')"
	).fetchone()
	assert line is not None
	found: datetime | None = line[0]
	return found
