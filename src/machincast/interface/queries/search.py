"""Requêtes de la recherche, celle de l'onglet Recherche et celle de chaque liste
(https://github.com/dascritch/machincast/issues/442, https://github.com/dascritch/machincast/issues/1005,
https://github.com/dascritch/machincast/issues/1009).

ELEMENTS décrit les éléments d'un genre, une ligne chacun : ses colonnes, ce qui ne va pas (problem), les textes qu'elle
montre (shown) et les codes de ceux que l'interface traduit (codes). Une même requête en garde ce qui répond aux critères
(found), le compte et en rend une page. Ses valeurs, liées en tête, sont toujours les mêmes : ce qui est cherché (query), et
ce que l'interface sait des éléments et pas la base (notes). Seuls le genre et le tri changent son texte.
"""

from typing import Any

import psycopg
from psycopg.rows import TupleRow, dict_row

from machincast.interface.queries.filtering import conditions
from machincast.interface.search_repository import After, Column, Criteria

Connection = psycopg.Connection[TupleRow]

QUERY = (
	"SELECT bound.text, bound.pattern, bound.matched, bound.ranked, bound.among, bound.zone, bound.tag"
	" FROM (VALUES (%s::text, %s::text, %s::text[], %s::text[], %s::bigint[], %s::text, %s::bigint))"
	" AS bound(text, pattern, matched, ranked, among, zone, tag)"
)
"""Le texte cherché, sans accents, et son expression régulière ; les codes dont un texte montré le contient ; tous les
codes, dans l'ordre de leur texte montré ; les seuls éléments où chercher ; le fuseau horaire du poste ; l'étiquette que
portent les sonores cherchés."""
NOTES = (
	"SELECT notes.id, notes.recurrence, notes.recurrence_key, notes.next_broadcast, notes.next_key,"
	" notes.replaces_items, notes.columns FROM jsonb_to_recordset(%s::jsonb) AS notes(id bigint, recurrence text,"
	" recurrence_key text, next_broadcast text, next_key text, replaces_items boolean, columns text[])"
)
"""Les notes (search_repository.Note), une par élément qui en a une."""
BREAK = "E'\\n'"
"""Entre deux textes d'une ligne : un texte à cheval sur deux colonnes ne se trouve pas."""
ADDED = f"array_to_string(n.columns, {BREAK})"
"""Les textes des colonnes des plugins."""


def _named(rank: int, category: str, table: str) -> str:
	"""Les éléments de cette table, que l'onglet Recherche cherche par leurs deux noms."""
	return (
		f"SELECT {rank} AS rank, '{category}' AS category, id, internal_name AS name, public_name, NULL AS problem,"
		f" NULL AS state, false AS audit_requested, concat_ws({BREAK}, internal_name, public_name) AS shown,"
		" NULL::text[] AS codes, NULL::timestamptz AS created_at, NULL::integer AS plays, NULL AS artist, NULL AS title"
		f" FROM {table} WHERE deleted_at IS NULL"
	)


SOUND = (
	"SELECT 4 AS rank, 'sound' AS category, l.id, concat_ws(' – ', artist, title) AS name, NULL AS public_name,"
	" CASE WHEN state IN ('corrupt', 'unsupported') THEN state::text END AS problem, state::text AS state, audit_requested"
)
"""Ce que l'onglet Recherche et la liste des sonores montrent d'un sonore, l dans la vue located_sounds."""
SECONDS = "floor(extract(epoch FROM duration))::bigint"
DURATION = (
	f"CASE WHEN {SECONDS} >= 3600 THEN ({SECONDS} / 3600)::text || ':'"
	f" || lpad((mod({SECONDS}, 3600) / 60)::text, 2, '0') || ':' || lpad(mod({SECONDS}, 60)::text, 2, '0')"
	f" ELSE ({SECONDS} / 60)::text || ':' || lpad(mod({SECONDS}, 60)::text, 2, '0') END"
)
"""La durée comme display.duration : « 3:34 », « 1:02:05 » ; longue à écrire, elle ne se compare qu'à des chiffres et des
deux-points."""
SOUNDS = (
	f"{SOUND}, artist, title, type::text AS type, duration, address, n.columns, concat_ws({BREAK}, artist, title, address,"
	f" CASE WHEN translate(query.text, '0123456789:', '') = '' THEN {DURATION} END, {ADDED}) AS shown,"
	" ARRAY['type ' || type, 'state ' || state || ' ' || audit_requested] AS codes, created_at, plays"
	" FROM located_sounds l CROSS JOIN query LEFT JOIN notes n ON n.id = l.id WHERE deleted_at IS NULL"
)
BANKS = (
	"SELECT 'bank' AS category, b.id, b.internal_name AS name, b.public_name, p.problem, b.mode::text AS mode, b.no_repeat,"
	f" d.directory, r.refused, n.columns, concat_ws({BREAK}, b.internal_name, b.public_name, d.directory, {ADDED}) AS shown,"
	" ARRAY['mode ' || b.mode, 'no_repeat ' || b.no_repeat, 'problem ' || p.problem] AS codes"
	" FROM banks b LEFT JOIN notes n ON n.id = b.id"
	" LEFT JOIN (SELECT bank_id, min(directory) AS directory FROM bank_directories GROUP BY bank_id) d"
	" ON d.bank_id = b.id LEFT JOIN (SELECT x.bank_id, count(*) AS refused FROM sounds s"
	" JOIN bank_sounds x ON x.sound_id = s.id WHERE s.state IN ('corrupt', 'unsupported') AND s.deleted_at IS NULL"
	" GROUP BY x.bank_id) r ON r.bank_id = b.id CROSS JOIN LATERAL (SELECT CASE WHEN NOT EXISTS (SELECT 1"
	" FROM bank_sounds x JOIN sounds s ON s.id = x.sound_id WHERE x.bank_id = b.id AND s.state = 'active'"
	" AND s.deleted_at IS NULL) THEN 'without_active_sound' WHEN r.refused > 0 THEN 'refused_sounds' END AS problem"
	# Sans OFFSET, PostgreSQL recopie ce calcul partout où problem sert, et le refait autant de fois.
	" OFFSET 0) p WHERE b.deleted_at IS NULL"
)
"""Chaque banque avec son premier répertoire et ses sonores refusés, comptés une seule fois pour toutes les banques
(https://github.com/dascritch/machincast/issues/780)."""
SEQUENCES = (
	"SELECT 'sequence' AS category, q.id, q.internal_name AS name, q.public_name, p.problem, n.columns,"
	f" concat_ws({BREAK}, q.internal_name, q.public_name, {ADDED}) AS shown, ARRAY['problem ' || p.problem] AS codes"
	" FROM sequences q LEFT JOIN notes n ON n.id = q.id CROSS JOIN LATERAL (SELECT CASE WHEN NOT EXISTS (SELECT 1"
	" FROM sequence_items x WHERE x.sequence_id = q.id) THEN 'empty_sequence' END AS problem OFFSET 0) p"
	" WHERE q.deleted_at IS NULL"
)
STREAM_FALLBACKS = (
	"SELECT DISTINCT x.event_id FROM events f JOIN unfolded_items x ON x.event_id = f.id"
	" LEFT JOIN bank_sounds b ON b.bank_id = x.bank_id JOIN sounds s ON s.id = COALESCE(x.sound_id, b.sound_id)"
	" WHERE f.priority = 'fallback' AND s.type = 'stream' AND s.deleted_at IS NULL"
)
"""Les secours qui font appel à un stream, directement, par une banque ou par une séquence
(https://github.com/dascritch/machincast/issues/403)."""
EVENTS = (
	"SELECT 'event' AS category, e.id, e.internal_name AS name, e.public_name, p.problem, e.priority,"
	" e.recurrence_days = '{}' AS once, e.starts_at, e.ends_at, t.start_text, t.end_text, n.recurrence, n.recurrence_key,"
	f" n.next_broadcast, n.next_key, n.columns, concat_ws({BREAK}, e.internal_name, e.public_name, t.start_text,"
	f" t.end_text, n.recurrence, n.next_broadcast, {ADDED}) AS shown,"
	" ARRAY['priority ' || e.priority, 'problem ' || p.problem] AS codes"
	f" FROM events e CROSS JOIN query LEFT JOIN notes n ON n.id = e.id LEFT JOIN ({STREAM_FALLBACKS}) s"
	" ON s.event_id = e.id CROSS JOIN LATERAL (SELECT to_char(e.starts_at AT TIME ZONE query.zone, f.shape) AS start_text,"
	" to_char(e.ends_at AT TIME ZONE query.zone, f.shape) AS end_text FROM (SELECT CASE WHEN e.recurrence_days = '{}'"
	" THEN 'YYYY-MM-DD HH24:MI' ELSE 'HH24:MI' END AS shape) f) t"
	" CROSS JOIN LATERAL (SELECT CASE WHEN s.event_id IS NOT NULL THEN 'fallback_not_local'"
	# Une liste vide qui prête son nom n'est pas une anomalie (https://github.com/dascritch/machincast/issues/399).
	" WHEN NOT EXISTS (SELECT 1 FROM event_items x WHERE x.event_id = e.id) AND e.end_of_list <> 'lend_name'"
	" AND n.replaces_items IS NOT TRUE THEN 'empty_event' END AS problem OFFSET 0) p WHERE e.deleted_at IS NULL"
)
FEEDS = (
	"SELECT 'feed' AS category, f.id, f.name, NULL AS public_name, NULL AS problem, f.url AS address, c.streams, n.columns,"
	f" concat_ws({BREAK}, f.name, f.url, c.streams, {ADDED}) AS shown, NULL::text[] AS codes"
	" FROM feeds f LEFT JOIN notes n ON n.id = f.id CROSS JOIN LATERAL (SELECT count(*) AS streams FROM sounds s"
	" WHERE s.feed_id = f.id AND s.deleted_at IS NULL) c"
)
ELEMENTS = {
	None: " UNION ALL ".join(
		[
			_named(1, "event", "events"),
			_named(2, "sequence", "sequences"),
			_named(3, "bank", "banks"),
			f"{SOUND}, concat_ws({BREAK}, artist, title) AS shown, NULL::text[] AS codes, created_at, plays, artist, title"
			" FROM located_sounds l WHERE deleted_at IS NULL",
		]
	),
	"sound": SOUNDS,
	"bank": BANKS,
	"sequence": SEQUENCES,
	"event": EVENTS,
	"feed": FEEDS,
}
"""Les éléments où chercher, selon le genre ; None, tous sauf les feeds. Jamais un élément supprimé
(https://github.com/dascritch/machincast/issues/267)."""

COLUMNS = {
	None: (
		"rank, category, id, name, public_name, problem, state, audit_requested, shown, codes, created_at, plays,"
		" artist, title"
	),
	"sound": (
		"rank, category, id, name, public_name, problem, state, audit_requested, artist, title, type, duration, address,"
		" columns, shown, codes, created_at, plays"
	),
	"bank": "category, id, name, public_name, problem, mode, no_repeat, directory, refused, columns, shown, codes",
	"sequence": "category, id, name, public_name, problem, columns, shown, codes",
	"event": (
		"category, id, name, public_name, problem, priority, once, starts_at, ends_at, start_text, end_text, recurrence,"
		" recurrence_key, next_broadcast, next_key, columns, shown, codes"
	),
	"feed": "category, id, name, public_name, problem, address, streams, columns, shown, codes",
}
"""Les colonnes de chaque genre, dans l'ordre de ELEMENTS, lues par _found et page_after : une liste explicite, jamais `*`
(https://github.com/dascritch/machincast/issues/1176)."""
BANKS_OF = (
	"(SELECT string_agg(b.internal_name, ', ' ORDER BY lower(b.internal_name), b.id) FROM bank_sounds x"
	" JOIN banks b ON b.id = x.bank_id"
	" WHERE found.category = 'sound' AND x.sound_id = found.id AND b.deleted_at IS NULL)"
)
"""Les banques d'un sonore trouvé (https://github.com/dascritch/machincast/issues/1031) : lues pour les seules lignes d'une page, ou
pour toutes quand elles la trient."""
COMMON = "category, id AS identifier, name, public_name, problem"
OF_SOUND = f"created_at, {BANKS_OF} AS banks, plays"
FIELDS = {
	None: f"{COMMON}, state, audit_requested, artist, title, {OF_SOUND}",
	"sound": (
		f"{COMMON}, columns, state, audit_requested, artist, title, type AS sound_type, duration, address, {OF_SOUND}"
	),
	"bank": f"{COMMON}, columns, mode, no_repeat, directory, refused",
	"sequence": f"{COMMON}, columns",
	"event": f"{COMMON}, columns, priority, start_text AS start, end_text AS end, recurrence, next_broadcast",
	"feed": f"{COMMON}, columns, address, streams",
}
"""Les champs de ce qui est rendu (search_repository.Found), selon le genre cherché, avant les deux comptes (COUNTS).
Jamais un calcul sous le nom d'une colonne : ORDER BY trierait par lui, et non par elle."""
COUNTS = "(SELECT count(*) AS total, count(problem) AS anomalies FROM found) counts"

NATURAL = {
	None: "rank, lower(name), id",
	"sound": "artist NULLS LAST, title, id",
	"bank": "name, id",
	"sequence": "name, id",
	"event": "priority DESC, name, id",
	"feed": "name, id",
}
"""L'ordre d'avant tout clic sur un titre, selon le genre cherché ; il départage aussi les lignes égales d'un tri."""


def _by_text(code: str) -> str:
	"""Le tri d'une valeur que l'interface traduit : par son texte montré."""
	return f"array_position(ranked, {code}) {{direction}} NULLS LAST"


def _by_moment(moment: str) -> str:
	"""Le tri d'un début (« start ») ou d'une fin (« end ») : les événements qui reviennent, once faux, par l'heure, puis les
	autres, par la date. La date de ceux qui reviennent ne départage que les heures égales."""
	return (
		f"CASE WHEN {moment}s_at IS NOT NULL THEN once END {{direction}} NULLS LAST, {moment}_text {{direction}},"
		f" {moment}s_at {{direction}}"
	)


SORTS = {
	Column.CATEGORY: "rank {direction}",
	Column.NAME: "lower(name) {direction}",
	Column.PUBLIC_NAME: "NULLIF(lower(public_name), '') {direction} NULLS LAST",
	Column.ANOMALY: "problem IS NOT NULL {direction}",
	Column.PROBLEM: _by_text("'problem ' || problem"),
	Column.ARTIST: "lower(COALESCE(artist, '')) COLLATE \"C\" {direction}",
	Column.TITLE: "lower(COALESCE(title, '')) COLLATE \"C\" {direction}",
	Column.TYPE: _by_text("'type ' || type"),
	Column.STATE: _by_text("'state ' || state || ' ' || audit_requested"),
	Column.DURATION: (
		"CASE WHEN type = 'stream' THEN 2 WHEN duration IS NULL THEN 1 ELSE 0 END {direction}, duration {direction}"
	),
	Column.ADDRESS: 'lower(address) COLLATE "C" {direction}',
	Column.MODE: _by_text("'mode ' || mode"),
	Column.NO_REPEAT: _by_text("'no_repeat ' || no_repeat"),
	Column.DIRECTORY: "lower(directory) {direction} NULLS LAST",
	Column.PRIORITY: "priority {reverse}",
	Column.START: _by_moment("start"),
	Column.END: _by_moment("end"),
	Column.RECURRENCE: "NULLIF(recurrence_key, '') COLLATE \"C\" {direction} NULLS LAST",
	Column.NEXT_BROADCAST: "NULLIF(next_key, '') COLLATE \"C\" {direction} NULLS LAST",
	Column.STREAMS: "streams {direction}",
	Column.CREATED: "created_at {direction} NULLS LAST",
	Column.BANKS: f"lower({BANKS_OF}) {{direction}} NULLS LAST",
	Column.PLAYS: "plays {direction} NULLS LAST",
}
"""Le tri de chaque colonne. Parmi les sonores, un fichier pas encore mesuré vient après les durées connues, et un stream,
sans fin, en dernier (https://github.com/dascritch/machincast/issues/302)."""
DIRECTIONS = {False: "ASC", True: "DESC"}


FILTERED = {
	"artist": "CASE WHEN category = 'sound' THEN COALESCE(artist, '') END",
	"title": "CASE WHEN category = 'sound' THEN COALESCE(title, '') END",
	"location": "address",
	"category": "category",
	"type": "type",
	"state": "state",
	"public_name": "COALESCE(public_name, '')",
	"mode": "mode",
	"priority": "priority::text",
}
"""Ce que compare chaque filtre (https://github.com/dascritch/machincast/issues/827), sur les colonnes de ELEMENTS. Un
élément qui n'est pas un sonore n'est pas un sonore sans artiste."""


def _tagged(criteria: Criteria) -> str:
	"""Le critère de l'étiquette (https://github.com/dascritch/machincast/issues/1099), sur les colonnes de ELEMENTS."""
	if criteria.tagging is None:
		return ""
	if criteria.tagging.tag is None:
		return " AND category = 'sound' AND NOT EXISTS (SELECT 1 FROM sound_tags x WHERE x.sound_id = elements.id)"
	return " AND category = 'sound' AND id IN (SELECT x.sound_id FROM sound_tags x WHERE x.tag_id = (SELECT tag FROM query))"


def _found(criteria: Criteria) -> str:
	"""Le début des deux requêtes : les valeurs, puis ce qui répond aux critères, gardé pour ne le chercher qu'une fois.
	Sans texte, tous les sonores répondent, et les garder coûterait plus que de les relire."""
	kept = "MATERIALIZED"
	if (criteria.category == "sound") and (criteria.text == ""):
		kept = "NOT MATERIALIZED"
	return (
		f"WITH query AS ({QUERY}), notes AS ({NOTES}), found AS {kept} (SELECT {COLUMNS[criteria.category]}"
		f" FROM ({ELEMENTS[criteria.category]}) elements CROSS JOIN query WHERE (among IS NULL OR id = ANY(among))"
		f" AND (text = '' OR shown ~ pattern OR codes && matched){_tagged(criteria)}"
		f"{conditions(criteria.filters, FILTERED)})"
	)


def _order(criteria: Criteria) -> str:
	"""La colonne choisie, puis l'ordre d'avant tout clic."""
	natural = NATURAL[criteria.category]
	if criteria.sort is None:
		return natural
	if isinstance(criteria.sort, int):
		chosen = f"NULLIF(lower(columns[{criteria.sort + 1}]), '') {{direction}} NULLS LAST"
	else:
		chosen = SORTS[criteria.sort]
	directions = {"direction": DIRECTIONS[criteria.descending], "reverse": DIRECTIONS[not criteria.descending]}
	return f"{chosen.format(**directions)}, {natural}"


def run_uncompiled(connection: Connection) -> None:
	"""Les requêtes de cette transaction se passent de la compilation de PostgreSQL (JIT), qui leur prend plus de temps
	qu'elle ne leur en gagne."""
	connection.execute("SET LOCAL jit = off")


def first_page(
	connection: Connection, criteria: Criteria, values: list[object], limit: int | None
) -> list[dict[str, Any]]:
	"""Les premiers éléments trouvés ; values, celles de QUERY, de NOTES, puis des filtres."""
	return (
		connection.cursor(row_factory=dict_row)
		.execute(
			f"{_found(criteria)} SELECT {FIELDS[criteria.category]}, total, anomalies"
			f" FROM found CROSS JOIN query CROSS JOIN {COUNTS} ORDER BY {_order(criteria)} LIMIT %s",
			[*values, limit],
		)
		.fetchall()
	)


def page_after(
	connection: Connection, criteria: Criteria, values: list[object], limit: int | None, after: After
) -> list[dict[str, Any]]:
	"""Les éléments qui suivent after dans ce qui se trouve aujourd'hui, pas au rang qu'il avait
	(https://github.com/dascritch/machincast/issues/567) : un élément ajouté ou retiré avant lui ne fait ni répéter ni
	sauter de ligne. S'il ne se trouve plus, ils suivent autant d'éléments qu'il y en a de lus."""
	return (
		connection.cursor(row_factory=dict_row)
		.execute(
			f"{_found(criteria)}, ordered AS (SELECT {COLUMNS[criteria.category]}, row_number() OVER (ORDER BY {_order(criteria)}) AS place"
			f" FROM found CROSS JOIN query) SELECT {FIELDS[criteria.category]}, total, anomalies"
			f" FROM ordered AS found CROSS JOIN {COUNTS}"
			" WHERE place > COALESCE((SELECT place FROM ordered WHERE category = %s AND id = %s), %s)"
			" ORDER BY place LIMIT %s",
			[*values, after.category, after.identifier, after.read, limit],
		)
		.fetchall()
	)


COUNTED = {
	"sound": "sounds WHERE deleted_at IS NULL",
	"bank": "banks WHERE deleted_at IS NULL",
	"sequence": "sequences WHERE deleted_at IS NULL",
	"event": "events WHERE deleted_at IS NULL",
	"feed": "feeds WHERE true",
}


def count_elements(connection: Connection, category: str, among: list[int] | None) -> int:
	"""Tous les éléments de ce genre, ou ceux d'entre eux où chercher."""
	line = connection.execute(
		f"SELECT count(*) FROM {COUNTED[category]} AND (%s::bigint[] IS NULL OR id = ANY(%s::bigint[]))", (among, among)
	).fetchone()
	assert line is not None
	return int(line[0])
