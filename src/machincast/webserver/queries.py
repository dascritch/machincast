"""Les lectures du serveur web, au rôle machincast_webserver : le catalogue de l'API de l'intranet
(https://github.com/dascritch/machincast/issues/540), l'antenne passée et les sessions.

Les listes se lisent par pages, triées par identifiant : `after` le dernier identifiant reçu, `limit` lignes au plus.
Un élément supprimé n'est pas dans les listes ; sa fiche se lit encore, `deleted_at` renseigné. Les fonctions du
catalogue rendent des objets métier typés (machincast.webserver.catalogue_repository), celles de l'antenne passée aussi
(machincast.webserver.antenna_repository).
"""

from typing import Any

import psycopg
from psycopg.rows import TupleRow, dict_row

from machincast.webserver.antenna_repository import INCIDENTS, PLAYS, Incident, PastPlay
from machincast.webserver.catalogue_repository import (
	BankCard,
	BankItem,
	BankSummary,
	Directory,
	EventCard,
	EventItem,
	EventSummary,
	SequenceCard,
	SequenceItem,
	SequenceSummary,
	SoundCard,
	SoundSummary,
)

Connection = psycopg.Connection[TupleRow]
Row = dict[str, Any]

SOUND_SUMMARY = (
	"SELECT id, type::text AS type, artist, title, location, stream_url, state::text AS state, duration, modified_at"
	" FROM sounds"
)
BANK_SUMMARY = "SELECT id, internal_name, public_name, mode::text AS mode, no_repeat, modified_at FROM banks"
SEQUENCE_SUMMARY = "SELECT id, internal_name, public_name, modified_at FROM sequences"
EVENT_SUMMARY = (
	"SELECT id, internal_name, public_name, priority::text AS priority, starts_at, ends_at,"
	" recurrence_days::text[] AS recurrence_days, modified_at FROM events"
)
SOUND_CARD = (
	"SELECT id, type::text AS type, location, stream_url, feed_id, fallback_event_id, artist, title, music_metadata,"
	" crossfade_start, crossfade_end, max_plays, state::text AS state, hide_metadata, duration, broadcast_start,"
	" broadcast_end, file_modified_at, file_size, indexed_at, modified_at, mime_type, checked_at, detected_start,"
	" detected_end, silence_detection, audit_requested, audited_at, audit_threshold, deleted_at, missing_at,"
	" properties FROM sounds WHERE id = %s"
)
BANK_CARD = (
	"SELECT id, internal_name, public_name, mode::text AS mode, hide_metadata, no_repeat, modified_at,"
	" crossfade_start_rule::text AS crossfade_start_rule, crossfade_start,"
	" crossfade_end_rule::text AS crossfade_end_rule, crossfade_end, min_duration, max_duration, silence_detection,"
	" deleted_at, properties FROM banks WHERE id = %s"
)
SEQUENCE_CARD = (
	"SELECT id, internal_name, public_name, hide_metadata, modified_at, deleted_at, properties"
	" FROM sequences WHERE id = %s"
)
EVENT_CARD = (
	"SELECT id, internal_name, public_name, priority::text AS priority, starts_at, ends_at,"
	" recurrence_days::text[] AS recurrence_days, hide_metadata, modified_at, deleted_at,"
	" end_of_list::text AS end_of_list, properties,"
	" (properties ->> 'end_fallback_event')::bigint AS end_fallback_event_id,"
	" (properties ->> 'stream_fallback_event')::bigint AS stream_fallback_event_id"
	" FROM events WHERE id = %s"
)
EVENT_ITEMS = (
	"SELECT i.position, i.sound_id, i.bank_id, i.sequence_id,"
	" COALESCE(NULLIF(concat_ws(' – ', s.artist, s.title), ''), s.location, b.internal_name, q.internal_name)"
	" AS name FROM event_items i LEFT JOIN sounds s ON s.id = i.sound_id LEFT JOIN banks b ON b.id = i.bank_id"
	" LEFT JOIN sequences q ON q.id = i.sequence_id WHERE i.event_id = %s ORDER BY i.position"
)
SEQUENCE_ITEMS = (
	"SELECT i.position, i.sound_id, i.bank_id,"
	" COALESCE(NULLIF(concat_ws(' – ', s.artist, s.title), ''), s.location, b.internal_name) AS name"
	" FROM sequence_items i LEFT JOIN sounds s ON s.id = i.sound_id LEFT JOIN banks b ON b.id = i.bank_id"
	" WHERE i.sequence_id = %s ORDER BY i.position"
)
BANK_ITEMS = (
	"SELECT l.position, l.sound_id, COALESCE(NULLIF(concat_ws(' – ', s.artist, s.title), ''), s.location) AS name,"
	" s.state::text AS state FROM bank_sounds l JOIN sounds s ON s.id = l.sound_id WHERE l.bank_id = %s"
	" ORDER BY l.position"
)
BANK_DIRECTORIES = "SELECT directory, scanned_at FROM bank_directories WHERE bank_id = %s ORDER BY directory"


def _rows(connection: Connection, query: str, parameters: tuple[object, ...]) -> list[Row]:
	with connection.transaction(), connection.cursor(row_factory=dict_row) as cursor:
		return list(cursor.execute(query, parameters).fetchall())


# ─── Le catalogue (https://github.com/dascritch/machincast/issues/1177) ───


def sound_page(connection: Connection, after: int, limit: int) -> list[SoundSummary]:
	"""Une page de sonores non supprimés, d'identifiant plus grand que after."""
	rows = _rows(
		connection, f"{SOUND_SUMMARY} WHERE deleted_at IS NULL AND id > %s ORDER BY id LIMIT %s", (after, limit)
	)
	return [SoundSummary(**row) for row in rows]


def bank_page(connection: Connection, after: int, limit: int) -> list[BankSummary]:
	"""Une page de banques non supprimées, d'identifiant plus grand que after."""
	rows = _rows(
		connection, f"{BANK_SUMMARY} WHERE deleted_at IS NULL AND id > %s ORDER BY id LIMIT %s", (after, limit)
	)
	return [BankSummary(**row) for row in rows]


def sequence_page(connection: Connection, after: int, limit: int) -> list[SequenceSummary]:
	"""Une page de séquences non supprimées, d'identifiant plus grand que after."""
	rows = _rows(
		connection, f"{SEQUENCE_SUMMARY} WHERE deleted_at IS NULL AND id > %s ORDER BY id LIMIT %s", (after, limit)
	)
	return [SequenceSummary(**row) for row in rows]


def event_page(connection: Connection, after: int, limit: int) -> list[EventSummary]:
	"""Une page d'événements non supprimés, d'identifiant plus grand que after."""
	rows = _rows(
		connection, f"{EVENT_SUMMARY} WHERE deleted_at IS NULL AND id > %s ORDER BY id LIMIT %s", (after, limit)
	)
	entries = []
	for row in rows:
		row["recurrence_days"] = tuple(row["recurrence_days"])
		entries.append(EventSummary(**row))
	return entries


def sound_card(connection: Connection, identifier: int) -> SoundCard | None:
	"""La fiche d'un sonore, ou None s'il n'existe pas."""
	rows = _rows(connection, SOUND_CARD, (identifier,))
	if rows == []:
		return None
	return SoundCard(**rows[0])


def bank_card(connection: Connection, identifier: int) -> BankCard | None:
	"""La fiche d'une banque, ses sonores et ses répertoires compris, ou None si elle n'existe pas."""
	rows = _rows(connection, BANK_CARD, (identifier,))
	if rows == []:
		return None
	items = [BankItem(**row) for row in _rows(connection, BANK_ITEMS, (identifier,))]
	directories = [Directory(**row) for row in _rows(connection, BANK_DIRECTORIES, (identifier,))]
	return BankCard(**rows[0], items=items, directories=directories)


def sequence_card(connection: Connection, identifier: int) -> SequenceCard | None:
	"""La fiche d'une séquence, ses éléments compris, ou None si elle n'existe pas."""
	rows = _rows(connection, SEQUENCE_CARD, (identifier,))
	if rows == []:
		return None
	items = [SequenceItem(**row) for row in _rows(connection, SEQUENCE_ITEMS, (identifier,))]
	return SequenceCard(**rows[0], items=items)


def event_card(connection: Connection, identifier: int) -> EventCard | None:
	"""La fiche d'un événement, ses éléments compris, ou None s'il n'existe pas."""
	rows = _rows(connection, EVENT_CARD, (identifier,))
	if rows == []:
		return None
	row = rows[0]
	row["recurrence_days"] = tuple(row["recurrence_days"])
	items = [EventItem(**line) for line in _rows(connection, EVENT_ITEMS, (identifier,))]
	return EventCard(**row, items=items)


# ─── L'antenne passée (https://github.com/dascritch/machincast/issues/1177) ───


def incidents(connection: Connection, count: int = INCIDENTS) -> list[Incident]:
	"""Les incidents seulement, les plus récents en tête, avec ce qu'ils concernent."""
	rows = _rows(
		connection,
		"SELECT l.id, l.logged_at, l.kind, l.message, l.sound_id, l.bank_id, l.event_id,"
		" COALESCE(NULLIF(concat_ws(' – ', s.artist, s.title), ''), s.location) AS sound, b.internal_name AS bank,"
		" e.internal_name AS event FROM log l LEFT JOIN sounds s ON s.id = l.sound_id"
		" LEFT JOIN banks b ON b.id = l.bank_id LEFT JOIN events e ON e.id = l.event_id"
		" WHERE l.level = 'incident' ORDER BY l.logged_at DESC, l.id DESC LIMIT %s",
		(count,),
	)
	return [Incident(**row) for row in rows]


def previous_plays(connection: Connection, count: int = PLAYS) -> list[PastPlay]:
	"""Les derniers passages terminés, le plus récent en tête : début, fin, et ce qui les a joués."""
	rows = _rows(
		connection,
		"SELECT sound_id, artist, title, location, started_at AS start, ended_at AS end, played_duration AS duration,"
		" event_id, event, sequence_id, sequence, bank_id, bank FROM named_plays"
		" WHERE ended_at IS NOT NULL ORDER BY started_at DESC, id DESC LIMIT %s",
		(count,),
	)
	return [PastPlay(**row) for row in rows]


# ─── Sessions (machincast.webserver.sessions, https://github.com/dascritch/machincast/issues/539) ───
# Sans transaction : machincast.webserver.sessions_postgres les ouvre, et y enchaîne ces requêtes.

STATE_NOW = (
	"CASE WHEN (s.state = 'pending' AND s.validate_before < clock_timestamp())"
	" OR (s.state = 'valid' AND s.expires_at < clock_timestamp()) THEN 'invalid' ELSE s.state::text END"
)
"""L'état d'une session à l'instant, son délai passé : invalide."""


def password_of(connection: Connection, name: str) -> TupleRow | None:
	"""L'identifiant et l'empreinte du mot de passe du compte actif à ce nom."""
	return connection.execute(
		"SELECT id, password_hash FROM api_users WHERE name = %s AND disabled_at IS NULL", (name,)
	).fetchone()


def lock_user(connection: Connection, lock: int, user: int) -> None:
	"""Le compte verrouillé jusqu'à la fin de la transaction, sans droit d'écriture sur api_users."""
	connection.execute("SELECT pg_advisory_xact_lock(%s, %s)", (lock, user))


def pending_count(connection: Connection, user: int) -> int:
	"""Les sessions à valider du compte."""
	row = connection.execute(
		"SELECT count(*) FROM api_sessions WHERE user_id = %s AND state = 'pending'", (user,)
	).fetchone()
	assert row is not None
	return int(row[0])


def insert_pending(
	connection: Connection,
	user: int,
	token_hash: str,
	code: str | None,
	client: tuple[str, str | None],
	minutes: int,
	steps: tuple[bool, bool] = (True, False),
) -> None:
	"""Une session à valider dans les minutes données : l'empreinte de son jeton, son code, aucun quand le pupitre
	suffit (https://github.com/dascritch/machincast/issues/600), le navigateur et l'adresse du poste distant, et ce
	qu'elle attend, le pupitre et l'application d'authentification (https://github.com/dascritch/machincast/issues/601)."""
	user_agent, address = client
	desk, totp = steps
	connection.execute(
		"INSERT INTO api_sessions (user_id, token_hash, code, user_agent, source_ip, validate_before, desk, totp)"
		" VALUES (%s, %s, %s, %s, %s, clock_timestamp() + make_interval(mins => %s), %s, %s)",
		(user, token_hash, code, user_agent, address, minutes, desk, totp),
	)


def insert_valid(
	connection: Connection, user: int, token_hash: str, client: tuple[str, str | None], hours: int
) -> None:
	"""Une session valide aussitôt, pour hours heures, sans validation au pupitre
	(https://github.com/dascritch/machincast/issues/600) : l'empreinte de son jeton, le navigateur et l'adresse du
	poste distant."""
	user_agent, address = client
	connection.execute(
		"INSERT INTO api_sessions (user_id, token_hash, user_agent, source_ip, state, validated_at, expires_at)"
		" SELECT %s, %s, %s, %s, 'valid', moment.now, moment.now + make_interval(hours => %s)"
		" FROM (SELECT clock_timestamp() AS now) moment",
		(user, token_hash, user_agent, address, hours),
	)


def expire_sessions(connection: Connection) -> None:
	"""Les sessions à valider dont le délai est passé, et les valides expirées, deviennent invalides."""
	connection.execute(
		"UPDATE api_sessions SET state = 'invalid', code = NULL, ended_at = clock_timestamp()"
		" WHERE (state = 'pending' AND validate_before < clock_timestamp())"
		" OR (state = 'valid' AND expires_at < clock_timestamp())"
	)


def session_of(connection: Connection, token_hash: str) -> TupleRow | None:
	"""La session de ce jeton, d'un compte actif : son identifiant, son compte, son rôle, son état à l'instant et sa
	fin ; sans rien écrire (https://github.com/dascritch/machincast/issues/553)."""
	return connection.execute(
		f"SELECT s.id, u.name, u.role::text, {STATE_NOW}, s.expires_at FROM api_sessions s"
		" JOIN api_users u ON u.id = s.user_id WHERE s.token_hash = %s AND u.disabled_at IS NULL",
		(token_hash,),
	).fetchone()


def pending_session(connection: Connection, token_hash: str, *, lock: bool = True) -> TupleRow | None:
	"""La session à valider de ce jeton, verrouillée sauf pour la lire : son identifiant, son code, ses essais, son
	acceptation au pupitre, si son délai est passé, ce qu'elle attend, le pupitre et l'application d'authentification,
	et son compte (https://github.com/dascritch/machincast/issues/601)."""
	locking = ""
	if lock:
		locking = " FOR UPDATE OF s"
	return connection.execute(
		"SELECT s.id, s.code, s.attempts, s.accepted_at, s.validate_before < clock_timestamp(), s.desk, s.totp,"
		" s.user_id FROM api_sessions s"
		f" WHERE s.token_hash = %s AND s.state = 'pending'{locking}",
		(token_hash,),
	).fetchone()


def clear_code(connection: Connection, session: object) -> None:
	"""Le code du pupitre, saisi : la session n'attend plus que l'application d'authentification."""
	connection.execute("UPDATE api_sessions SET code = NULL WHERE id = %s", (session,))


def has_authenticator(connection: Connection, user: int) -> bool:
	"""Le compte a une application d'authentification, sans lire sa clé."""
	row = connection.execute("SELECT totp_secret IS NOT NULL FROM api_users WHERE id = %s", (user,)).fetchone()
	return (row is not None) and (bool(row[0]))


def sealed_totp_key(connection: Connection, user: int) -> str | None:
	"""La clé, chiffrée, de l'application d'authentification du compte ; None sans elle."""
	row = connection.execute("SELECT totp_secret FROM api_users WHERE id = %s", (user,)).fetchone()
	if (row is None) or (row[0] is None):
		return None
	return str(row[0])


def known_browser(connection: Connection, user: int, token_hash: str) -> bool:
	"""Ce navigateur est connu du compte : sa dernière connexion notée."""
	return (
		connection.execute(
			"UPDATE api_browsers SET used_at = clock_timestamp() WHERE user_id = %s AND token_hash = %s",
			(user, token_hash),
		).rowcount
		> 0
	)


def remember_browser(connection: Connection, token_hash: str, session_hash: str) -> None:
	"""Le navigateur de cette session, retenu pour son compte, avec son navigateur."""
	connection.execute(
		"INSERT INTO api_browsers (user_id, token_hash, user_agent)"
		" SELECT user_id, %s, user_agent FROM api_sessions WHERE token_hash = %s",
		(token_hash, session_hash),
	)


def invalidate(connection: Connection, session: object) -> None:
	connection.execute(
		"UPDATE api_sessions SET state = 'invalid', code = NULL, ended_at = clock_timestamp() WHERE id = %s",
		(session,),
	)


def validate(connection: Connection, session: object, hours: int) -> None:
	"""La session validée pour hours heures : un seul instant pour la validation et la fin, elle dure exactement hours."""
	connection.execute(
		"UPDATE api_sessions SET state = 'valid', code = NULL, validated_at = moment.now,"
		" expires_at = moment.now + make_interval(hours => %s) FROM (SELECT clock_timestamp() AS now) moment"
		" WHERE id = %s",
		(hours, session),
	)


def exhaust(connection: Connection, session: object) -> None:
	"""Le dernier code faux permis : la session devient invalide."""
	connection.execute(
		"UPDATE api_sessions SET state = 'invalid', code = NULL, attempts = attempts + 1,"
		" ended_at = clock_timestamp() WHERE id = %s",
		(session,),
	)


def wrong_attempt(connection: Connection, session: object) -> None:
	connection.execute("UPDATE api_sessions SET attempts = attempts + 1 WHERE id = %s", (session,))


def end(connection: Connection, token_hash: str) -> None:
	"""La déconnexion : la session de ce jeton devient invalide."""
	connection.execute(
		"UPDATE api_sessions SET state = 'invalid', code = NULL, ended_at = clock_timestamp()"
		" WHERE token_hash = %s AND state <> 'invalid'",
		(token_hash,),
	)
