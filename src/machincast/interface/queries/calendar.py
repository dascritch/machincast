"""Requêtes du calendrier de la grille (https://github.com/dascritch/machincast/issues/442)."""

from datetime import date, datetime

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.calendar_repository import Play
from machincast.interface.grid_check_repository import CancelledSession
from machincast.shared.grid import Priority, wall_hour
from machincast.shared.public_text import fixed_name

Connection = psycopg.Connection[TupleRow]


def airplay(connection: Connection, since: datetime, until: datetime) -> list[Play]:
	"""Les passages commencés dans la période, en heure murale ; leur événement est celui à l'antenne, qui prête son nom
	(https://github.com/dascritch/machincast/issues/399)."""
	lines = connection.execute(
		"SELECT started_at, ended_at, named_event_id, event, event_priority::text FROM named_plays"
		" WHERE (started_at >= %s) AND (started_at < %s) ORDER BY started_at, id",
		(since, until),
	).fetchall()
	return [_play(*line) for line in lines]


def _play(start: datetime, end: datetime | None, id_event: int | None, name: str | None, priority: str | None) -> Play:
	arrival, rank = None, None
	if end is not None:
		arrival = wall_hour(end)
	if priority is not None:
		rank = Priority(priority)
	return Play(wall_hour(start), arrival, id_event, name, rank)


def public_names(connection: Connection) -> dict[int, str | None]:
	"""Le nom public de chaque événement, par identifiant ; None pour un format, qui ne nomme pas une émission
	(https://github.com/dascritch/machincast/issues/170)."""
	rows = connection.execute("SELECT id, public_name FROM events").fetchall()
	return {event: fixed_name(name) for event, name in rows}


def skip_session(connection: Connection, event: int, day: date) -> None:
	"""Saute la session de ce jour ; déjà sautée, elle le reste."""
	connection.execute("INSERT INTO event_skips (event_id, day) VALUES (%s, %s) ON CONFLICT DO NOTHING", (event, day))


def cancelled_sessions(connection: Connection, since: date) -> list[CancelledSession]:
	"""Les sessions sautées à partir de ce jour (https://github.com/dascritch/machincast/issues/703)."""
	lines = connection.execute(
		"SELECT event_id, day FROM event_skips WHERE day >= %s ORDER BY day, event_id", (since,)
	).fetchall()
	return [CancelledSession(*line) for line in lines]


def reinstate_session(connection: Connection, event: int, day: date) -> None:
	"""La session de ce jour de l'événement joue de nouveau (machincast.interface.sessions)."""
	connection.execute("DELETE FROM event_skips WHERE event_id = %s AND day = %s", (event, day))


# ─── Session décalée (https://github.com/dascritch/machincast/issues/631) ───

MOVED = (
	"INSERT INTO events (internal_name, public_name, priority, starts_at, ends_at, hide_metadata, end_of_list,"
	" properties)"
	" SELECT %s, public_name, priority, %s, %s, hide_metadata, end_of_list, properties"
	" FROM events WHERE id = %s RETURNING id"
)


def name_taken(connection: Connection, name: str) -> bool:
	"""Un événement, non supprimé, porte ce nom interne."""
	found = connection.execute(
		"SELECT 1 FROM events WHERE internal_name = %s AND deleted_at IS NULL", (name,)
	).fetchone()
	return found is not None


def copy_event(connection: Connection, event: int, name: str, start: datetime, end: datetime | None) -> int:
	"""Une copie ponctuelle de l'événement, sans jour de récurrence, de ce début et de cette fin : même nom public,
	priorité, masquage, fin de liste et propriétés (secours, plugins), mêmes éléments dans le même ordre. Son
	identifiant."""
	found = connection.execute(MOVED, (name, start, end, event)).fetchone()
	assert found is not None
	copy = int(str(found[0]))
	connection.execute(
		"INSERT INTO event_items (event_id, position, bank_id, sound_id, sequence_id)"
		" SELECT %s, position, bank_id, sound_id, sequence_id FROM event_items WHERE event_id = %s ORDER BY position",
		(copy, event),
	)
	return copy
