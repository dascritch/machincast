"""Requêtes des listes de l'interface : sonores, banques, séquences, événements et feeds (https://github.com/dascritch/machincast/issues/442)."""

import psycopg
from psycopg.rows import TupleRow

Connection = psycopg.Connection[TupleRow]

STREAMS_CALLED = (
	"SELECT EXISTS (SELECT 1 FROM sounds s WHERE s.type = 'stream' AND s.deleted_at IS NULL AND (s.id = ANY(%s)"
	" OR s.id IN (SELECT b.sound_id FROM bank_sounds b WHERE b.bank_id = ANY(%s))"
	" OR s.id IN (SELECT q.sound_id FROM sequence_items q WHERE q.sequence_id = ANY(%s))"
	" OR s.id IN (SELECT b.sound_id FROM sequence_items q JOIN bank_sounds b ON b.bank_id = q.bank_id"
	" WHERE q.sequence_id = ANY(%s))))"
)
"""Un stream parmi des sonores, des banques et des séquences, en une requête : les sonores, les banques, et deux fois
les séquences."""
EVENT_CALLS_STREAM = (
	"EXISTS (SELECT 1 FROM unfolded_items x JOIN sounds s ON s.id = x.sound_id"
	" OR EXISTS (SELECT 1 FROM bank_sounds b WHERE b.sound_id = s.id AND b.bank_id = x.bank_id)"
	" WHERE x.event_id = e.id AND s.type = 'stream' AND s.deleted_at IS NULL)"
)
"""L'événement e fait appel à un stream, directement, par une banque ou par une séquence. Il se cherche depuis les
streams, peu nombreux, et non depuis les sonores des banques (https://github.com/dascritch/machincast/issues/780)."""
SOUND_FIELDS = "s.id, s.artist, s.title, s.type::text, s.state::text, s.audit_requested, s.duration, s.address"
SOUND_TABLES = "FROM located_sounds s WHERE s.deleted_at IS NULL"
SOUND_ORDER = "s.artist NULLS LAST, s.title, s.id"
"""L'ordre de la base, avant tout clic sur un titre de colonne."""


def streams_called(connection: Connection, sounds: list[int], banks: list[int], sequences: list[int]) -> bool:
	"""Un stream parmi ces sonores, dans ces banques, ou dans ces séquences et leurs banques ; dans une transaction."""
	line = connection.execute(STREAMS_CALLED, (sounds, banks, sequences, sequences)).fetchone()
	return (line is not None) and (bool(line[0]))


def sounds(connection: Connection) -> list[TupleRow]:
	"""Les sonores non supprimés, dans l'ordre de la base."""
	return connection.execute(f"SELECT {SOUND_FIELDS} {SOUND_TABLES} ORDER BY {SOUND_ORDER}").fetchall()


def sound_counts(connection: Connection, where: str, values: list[object], anomalies: list[str]) -> TupleRow:
	"""Les sonores qui passent le filtre, ceux d'entre eux en anomalie, et tous ; where et ses values sont du code. L'état
	se teste avant le filtre, plus long à calculer (https://github.com/dascritch/machincast/issues/780)."""
	counts = connection.execute(
		f"SELECT count(*) FILTER (WHERE {where}), count(*) FILTER (WHERE s.state::text = ANY(%s) AND ({where})),"
		f" count(*) {SOUND_TABLES}",
		[*values, anomalies, *values],
	).fetchone()
	assert counts is not None
	return counts


def sound_page(
	connection: Connection, where: str, values: list[object], order: str, limit: int, offset: int
) -> list[TupleRow]:
	"""Une page des sonores qui passent le filtre ; where, order et leurs values sont du code, jamais une saisie."""
	return connection.execute(
		f"SELECT {SOUND_FIELDS} {SOUND_TABLES} AND ({where}) ORDER BY {order} LIMIT %s OFFSET %s",
		[*values, limit, offset],
	).fetchall()


def sound_page_after(
	connection: Connection, where: str, values: list[object], order: str, limit: int, after: int, offset: int
) -> list[TupleRow]:
	"""La page des sonores qui suivent le sonore after dans l'ordre et le filtre d'aujourd'hui, pas au rang qu'il avait
	(https://github.com/dascritch/machincast/issues/567) : un sonore ajouté ou retiré avant lui ne fait ni répéter ni
	sauter de ligne. Sorti du filtre ou supprimé, la page commence à offset, comme sound_page. where, order et leurs
	values sont du code, jamais une saisie, ceux de l'ordre avant ceux du filtre ; chaque ligne finit par son rang, à
	retirer."""
	return connection.execute(
		f"WITH ordered AS (SELECT {SOUND_FIELDS}, row_number() OVER (ORDER BY {order}) AS rank {SOUND_TABLES}"
		f" AND ({where})) SELECT * FROM ordered"
		" WHERE rank > COALESCE((SELECT rank FROM ordered WHERE id = %s), %s) ORDER BY rank LIMIT %s",
		[*values, after, offset, limit],
	).fetchall()


def banks(connection: Connection) -> list[TupleRow]:
	"""Les banques non supprimées, par nom, avec leur premier répertoire et leurs sonores en anomalie, comptés une seule
	fois pour toutes les banques (https://github.com/dascritch/machincast/issues/780)."""
	return connection.execute(
		"SELECT b.id, b.internal_name, b.public_name, b.mode::text, b.no_repeat,"
		" (SELECT min(r.directory) FROM bank_directories r WHERE r.bank_id = b.id),"
		" NOT EXISTS (SELECT 1 FROM bank_sounds x JOIN sounds s ON s.id = x.sound_id"
		" WHERE x.bank_id = b.id AND s.state = 'active' AND s.deleted_at IS NULL),"
		" COALESCE(a.sounds, 0) FROM banks b LEFT JOIN ("
		"SELECT x.bank_id, count(*) AS sounds FROM sounds s JOIN bank_sounds x ON x.sound_id = s.id"
		" WHERE s.state IN ('corrupt', 'unsupported') AND s.deleted_at IS NULL GROUP BY x.bank_id"
		") a ON a.bank_id = b.id WHERE b.deleted_at IS NULL ORDER BY b.internal_name, b.id"
	).fetchall()


def sequences(connection: Connection) -> list[TupleRow]:
	"""Les séquences non supprimées, par nom, avec si elles sont vides."""
	return connection.execute(
		"SELECT q.id, q.internal_name, q.public_name,"
		" NOT EXISTS (SELECT 1 FROM sequence_items e WHERE e.sequence_id = q.id)"
		" FROM sequences q WHERE q.deleted_at IS NULL ORDER BY q.internal_name, q.id"
	).fetchall()


def feeds(connection: Connection) -> list[TupleRow]:
	"""Les feeds, par nom, avec le nombre de streams qui suivent chacun."""
	return connection.execute(
		"SELECT m.id, m.name, m.url,"
		" (SELECT count(*) FROM sounds s WHERE s.feed_id = m.id AND s.deleted_at IS NULL)"
		" FROM feeds m ORDER BY m.name, m.id"
	).fetchall()


def events(connection: Connection) -> list[TupleRow]:
	"""Du plus prioritaire au moins prioritaire, puis par nom."""
	return connection.execute(
		"SELECT e.id, e.internal_name, e.public_name, e.priority::text, e.starts_at, e.ends_at,"
		" e.recurrence_days::text[],"
		# Une liste vide qui prête son nom n'est pas une anomalie (https://github.com/dascritch/machincast/issues/399).
		" NOT EXISTS (SELECT 1 FROM event_items x WHERE x.event_id = e.id) AND e.end_of_list <> 'lend_name',"
		# Un secours non local (https://github.com/dascritch/machincast/issues/403).
		f" e.priority = 'fallback' AND {EVENT_CALLS_STREAM}"
		# e.priorite : l'ordre du type énuméré, pas celui du texte de la colonne affichée.
		" FROM events e WHERE e.deleted_at IS NULL ORDER BY e.priority DESC, e.internal_name, e.id"
	).fetchall()
