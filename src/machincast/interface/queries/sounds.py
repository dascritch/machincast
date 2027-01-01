"""Requêtes de la fiche d'un sonore (https://github.com/dascritch/machincast/issues/442)."""

from collections.abc import Mapping, Sequence
from dataclasses import replace
from datetime import datetime
from typing import Any

import psycopg
from psycopg import sql
from psycopg.rows import TupleRow, args_row, scalar_row
from psycopg.types.json import Jsonb

from machincast.interface.fine_settings_repository import Edge, StoredSettings
from machincast.interface.on_air_repository import StoredPlan
from machincast.interface.sound_checks_repository import CheckedSound
from machincast.interface.sound_uses_repository import PlayIncident, Relation, SoundPlay
from machincast.interface.sounds_repository import FeedChoice, StoredSound

Connection = psycopg.Connection[TupleRow]

RELATION_LISTS = {
	"sequence": ("sequence_items", "sequence_id"),
	"bank": ("bank_sounds", "bank_id"),
	"event": ("event_items", "event_id"),
}
MUSIC = "music_metadata."
"""Ce qui précède, dans edited_fields, la clé d'une métadonnée musicale."""


def feeds(connection: Connection) -> list[FeedChoice]:
	"""Les feeds, par nom."""
	rows = connection.cursor(row_factory=args_row(FeedChoice))
	return rows.execute("SELECT id, name, url FROM feeds ORDER BY name").fetchall()


def read_sound(connection: Connection, sound: int) -> StoredSound | None:
	"""Les colonnes suivent l'ordre des champs de StoredSound."""
	rows = connection.cursor(row_factory=args_row(StoredSound))
	return rows.execute(
		"SELECT s.type::text, s.location, s.stream_url, s.feed_id, m.url, s.fallback_event_id,"
		" s.artist, s.title, s.music_metadata, s.crossfade_start, s.crossfade_end, s.max_plays,"
		" s.state::text, s.hide_metadata, s.duration, s.broadcast_start, s.broadcast_end, s.edited_fields,"
		" s.mime_type, s.checked_at, s.silence_detection, s.detected_start, s.detected_end,"
		" s.audited_at IS NOT NULL, s.properties"
		" FROM sounds s LEFT JOIN feeds m ON m.id = s.feed_id WHERE s.id = %s",
		(sound,),
	).fetchone()


def write_properties(connection: Connection, sound: int, values: Mapping[str, object]) -> None:
	"""Écrit ces propriétés du sonore, ou en retire la clé d'une valeur None ; les autres propriétés (dont la mesure de
	l'indexeur) sont gardées."""
	connection.execute(
		"UPDATE sounds SET properties = (properties - %s::text[]) || jsonb_strip_nulls(%s) WHERE id = %s",
		(list(values), Jsonb(dict(values)), sound),
	)


def insert_stream(connection: Connection, stream_url: str | None, feed: int | None) -> int:
	"""Un nouveau stream entre en base avec son adresse ; ses autres champs s'écrivent comme une modification."""
	created = connection.execute(
		"INSERT INTO sounds (type, stream_url, feed_id, state) VALUES ('stream', %s, %s, 'active') RETURNING id",
		(stream_url, feed),
	).fetchone()
	assert created is not None
	return int(str(created[0]))


def forget_edited(connection: Connection, sound: int, fields: list[str]) -> None:
	"""Ces champs ne sont plus saisis à la main : l'indexeur les remplit de nouveau
	(https://github.com/dascritch/machincast/issues/388)."""
	connection.execute(
		"UPDATE sounds SET edited_fields = ARRAY(SELECT field FROM unnest(edited_fields) AS field"
		" WHERE NOT field = ANY(%s)) WHERE id = %s",
		(fields, sound),
	)


def edited_fields(connection: Connection, sound: int) -> list[str] | None:
	"""Les champs que l'indexeur ne change plus, verrouillés pour la modification ; None si le sonore est absent."""
	rows = connection.cursor(row_factory=scalar_row)
	found: list[str] | None = rows.execute(
		"SELECT edited_fields FROM sounds WHERE id = %s FOR UPDATE", (sound,)
	).fetchone()
	return found


def update_fields(connection: Connection, sound: int, fields: Mapping[str, object], edited: list[str]) -> None:
	"""Écrit ces champs, et la liste de ceux saisis à la main ; une métadonnée musicale à None perd sa clé."""
	columns = {name: value for name, value in fields.items() if not name.startswith(MUSIC)}
	music = {name.removeprefix(MUSIC): value for name, value in fields.items() if name.startswith(MUSIC)}
	assignments: list[sql.Composable] = [sql.SQL("{} = %s").format(sql.Identifier(column)) for column in columns]
	assignments.append(sql.SQL("music_metadata = (music_metadata - %s::text[]) || jsonb_strip_nulls(%s)"))
	assignments.append(sql.SQL("edited_fields = %s"))
	if not {"state", "broadcast_start", "broadcast_end"}.isdisjoint(columns):
		# Ce que le sonore était avant « Activer maintenant » ne vaut plus
		# (https://github.com/dascritch/machincast/issues/962).
		assignments.append(sql.SQL("properties = properties - 'before_enabling'"))
	query = sql.SQL("UPDATE sounds SET {} WHERE id = %s").format(sql.SQL(", ").join(assignments))
	connection.execute(query, [*columns.values(), list(music), Jsonb(music), edited, sound])


def schedule(connection: Connection, sound: int, instant: datetime) -> None:
	"""Un sonore activé dont la date de début est ultérieure à cet instant est programmé, et un sonore programmé sans date
	de début ultérieure est actif (https://github.com/dascritch/machincast/issues/962)."""
	connection.execute(
		"UPDATE sounds SET state = CASE WHEN broadcast_start > %s THEN 'scheduled'::sound_state ELSE 'active' END"
		" WHERE id = %s AND state IN ('active', 'scheduled')",
		(instant, sound),
	)


def remove_relation(connection: Connection, category: str, item: int, sound: int) -> None:
	"""Retire le sonore de la liste de cette séquence, banque ou cet événement."""
	table, column = RELATION_LISTS[category]
	connection.execute(
		sql.SQL("DELETE FROM {} WHERE {} = %s AND sound_id = %s").format(sql.Identifier(table), sql.Identifier(column)),
		(item, sound),
	)


def relations(connection: Connection, sound: int) -> list[Relation]:
	"""Les séquences, banques et événements dont la liste cite le sonore ; pour une banque, si elle le joue sans ses
	silences détectés (https://github.com/dascritch/machincast/issues/672)."""
	rows = connection.cursor(row_factory=args_row(Relation))
	return rows.execute(
		"SELECT category, id, name, minimum, maximum, silence_detection FROM ("
		" SELECT 1 AS rank, 'sequence' AS category, q.id, q.internal_name AS name, NULL::interval AS minimum,"
		"  NULL::interval AS maximum, false AS silence_detection FROM sequences q"
		"  WHERE q.deleted_at IS NULL"
		"  AND EXISTS (SELECT 1 FROM sequence_items x WHERE x.sequence_id = q.id AND x.sound_id = %s)"
		" UNION ALL SELECT 2, 'bank', b.id, b.internal_name, b.min_duration, b.max_duration, b.silence_detection"
		"  FROM banks b WHERE b.deleted_at IS NULL"
		"  AND EXISTS (SELECT 1 FROM bank_sounds x WHERE x.bank_id = b.id AND x.sound_id = %s)"
		" UNION ALL SELECT 3, 'event', e.id, e.internal_name, NULL, NULL, false FROM events e"
		"  WHERE e.deleted_at IS NULL"
		"  AND EXISTS (SELECT 1 FROM event_items x WHERE x.event_id = e.id AND x.sound_id = %s)"
		") r ORDER BY rank, name, id",
		(sound, sound, sound),
	).fetchall()


def bank_directories(connection: Connection, bank: int) -> list[str]:
	"""Les répertoires de la banque, par nom."""
	rows = connection.cursor(row_factory=scalar_row)
	return rows.execute(
		"SELECT directory FROM bank_directories WHERE bank_id = %s ORDER BY directory", (bank,)
	).fetchall()


def _play(moments: list[datetime], kinds: list[str], messages: list[str], *play: Any) -> SoundPlay:
	"""Un passage, après ses incidents, que la base rend en trois tableaux dans le même ordre."""
	incidents = [PlayIncident(*incident) for incident in zip(moments, kinds, messages, strict=True)]
	return replace(SoundPlay(*play), incidents=incidents)


def plays(connection: Connection, sound: int, limit: int) -> list[SoundPlay]:
	"""Les derniers passages, avec les alertes et incidents du log pendant chacun."""
	rows = connection.cursor(row_factory=args_row(_play))
	return rows.execute(
		"SELECT i.moments, i.kinds, i.messages,"
		" d.started_at, d.ended_at, d.played_duration, d.event, d.sequence, d.bank"
		" FROM named_plays d"
		" LEFT JOIN LATERAL ("
		"  SELECT COALESCE(array_agg(l.logged_at ORDER BY l.logged_at, l.id), '{}') AS moments,"
		"   COALESCE(array_agg(l.kind::text ORDER BY l.logged_at, l.id), '{}') AS kinds,"
		"   COALESCE(array_agg(l.message ORDER BY l.logged_at, l.id), '{}') AS messages"
		"  FROM log l WHERE l.sound_id = d.sound_id AND l.level <> 'info' AND l.logged_at >= d.started_at"
		"   AND (d.ended_at IS NULL OR l.logged_at <= d.ended_at)"
		" ) i ON true"
		" WHERE d.sound_id = %s"
		" ORDER BY d.started_at DESC, d.id DESC LIMIT %s",
		(sound, limit),
	).fetchall()


def checked(connection: Connection, identifiers: Sequence[int]) -> list[CheckedSound]:
	"""Ces sonores et leur état, par identifiant."""
	lines = connection.execute(
		"SELECT artist, title, location, state::text FROM sounds WHERE id = ANY(%s) ORDER BY id", (list(identifiers),)
	).fetchall()
	return [CheckedSound(*line) for line in lines]


def stored_plan(connection: Connection, bank: int | None, sound: int) -> StoredPlan | None:
	"""Ce qui place un fichier de durée connue comme la diffusion le joue, fourni par cette banque ou sans banque
	(https://github.com/dascritch/machincast/issues/230)."""
	line = connection.execute(
		"SELECT s.duration, s.detected_start, s.detected_end,"
		" s.silence_detection OR coalesce(b.silence_detection, false), s.crossfade_start, s.crossfade_end,"
		" s.audited_at IS NOT NULL, s.properties, s.edited_fields, b.crossfade_start_rule::text, b.crossfade_start,"
		" b.crossfade_end_rule::text, b.crossfade_end, b.properties"
		" FROM sounds s LEFT JOIN banks b ON b.id = %s"
		" WHERE s.id = %s AND s.type = 'file' AND s.duration IS NOT NULL",
		(bank, sound),
	).fetchone()
	if line is None:
		return None
	return StoredPlan(*line)


def fine_settings(connection: Connection, sound: int) -> StoredSettings | None:
	"""Les réglages de lecture d'un fichier de durée connue (https://github.com/dascritch/machincast/issues/823)."""
	line = connection.execute(
		"SELECT s.duration, s.detected_start, s.detected_end, s.silence_detection, s.crossfade_start,"
		" s.crossfade_end, s.audited_at IS NOT NULL, s.properties, s.edited_fields,"
		" EXISTS (SELECT 1 FROM bank_sounds bs JOIN banks b ON b.id = bs.bank_id"
		" WHERE bs.sound_id = s.id AND b.silence_detection AND b.deleted_at IS NULL)"
		" FROM sounds s WHERE s.id = %s AND s.type = 'file' AND s.duration IS NOT NULL",
		(sound,),
	).fetchone()
	if line is None:
		return None
	return StoredSettings(*line)


def files_without_crossfade(connection: Connection, edge: Edge) -> int:
	"""Les fichiers qui ne règlent pas eux-mêmes leur crossfade de ce côté
	(https://github.com/dascritch/machincast/issues/1006)."""
	column = sql.Identifier(f"crossfade_{edge}")
	(count,) = connection.cursor(row_factory=scalar_row).execute(
		sql.SQL("SELECT count(*) FROM sounds WHERE type = 'file' AND {} IS NULL").format(column)
	)
	return int(count)


def preview_row(connection: Connection, sound: int) -> TupleRow | None:
	"""Les champs de machincast.interface.preview_repository.StoredSource, dans leur ordre, jusqu'à la mémoire tampon, puis
	les propriétés du feed ; None si le sonore est absent."""
	return connection.execute(
		"SELECT s.type = 'stream', s.location, coalesce(s.stream_url, m.url), s.artist, s.title,"
		" s.duration, s.detected_start, s.detected_end, s.silence_detection,"
		" s.crossfade_start, s.crossfade_end, s.audited_at IS NOT NULL, m.buffer_duration, m.properties"
		" FROM sounds s LEFT JOIN feeds m ON m.id = s.feed_id WHERE s.id = %s",
		(sound,),
	).fetchone()


def identifiers_by_location(connection: Connection, locations: Sequence[str]) -> dict[str, int]:
	"""L'identifiant des sonores de ces emplacements, chemins ou adresses, pour filtrer les passages de la simulation
	(https://github.com/dascritch/machincast/issues/827)."""
	found = connection.execute(
		"SELECT address, id FROM located_sounds WHERE address = ANY(%s) AND deleted_at IS NULL", (list(locations),)
	)
	return dict(found.fetchall())
