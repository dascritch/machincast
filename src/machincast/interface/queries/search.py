"""Requêtes de la recherche, celle de l'onglet Recherche et celle du tableau des sonores
(https://github.com/dascritch/machincast/issues/442, https://github.com/dascritch/machincast/issues/1005).

Une seule requête cherche ce qui répond aux critères (found), le compte et en rend une page. Ses valeurs, liées en tête
(query), sont toujours les mêmes ; seuls le genre cherché et le tri changent son texte.
"""

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.search_repository import After, Column, Criteria

Connection = psycopg.Connection[TupleRow]

QUERY = (
	"SELECT %s::text AS text, %s::text AS pattern, %s::text[] AS types, %s::text[] AS states, %s::text[]"
	" AS ranked_types, %s::text[] AS ranked_states"
)
"""Le texte cherché, sans accents, et son expression régulière ; les types et les états dont le texte montré le contient ;
tous les types et tous les états, dans l'ordre de leur texte montré."""


def _named(rank: int, category: str, table: str) -> str:
	"""Les éléments de cette table dont un des deux noms contient le texte."""
	return (
		f"SELECT {rank} AS rank, '{category}' AS category, id, internal_name AS name, public_name, NULL AS artist,"
		" NULL AS title, NULL AS type, NULL AS state, false AS audit_requested, NULL::interval AS duration, NULL AS address"
		f" FROM {table} CROSS JOIN query"
		" WHERE deleted_at IS NULL AND (internal_name ~ query.pattern OR public_name ~ query.pattern)"
	)


def _sounds(condition: str) -> str:
	return (
		"SELECT 4 AS rank, 'sound' AS category, id, concat_ws(' – ', artist, title) AS name, NULL AS public_name, artist,"
		" title, type::text AS type, state::text AS state, audit_requested, duration, address"
		f" FROM located_sounds CROSS JOIN query WHERE deleted_at IS NULL AND ({condition})"
	)


NAMED = "artist ~ query.pattern OR title ~ query.pattern"
STATE = "state::text || ' ' || audit_requested"
"""L'état d'un sonore, et si son audit est demandé : « active false »."""
ANOMALY = "state IN ('corrupt', 'unsupported')"
SECONDS = "floor(extract(epoch FROM duration))::bigint"
DURATION = (
	f"CASE WHEN {SECONDS} >= 3600 THEN ({SECONDS} / 3600)::text || ':'"
	f" || lpad((mod({SECONDS}, 3600) / 60)::text, 2, '0') || ':' || lpad(mod({SECONDS}, 60)::text, 2, '0')"
	f" ELSE ({SECONDS} / 60)::text || ':' || lpad(mod({SECONDS}, 60)::text, 2, '0') END"
)
"""La durée comme display.duration : « 3:34 », « 1:02:05 »."""
SHOWN = (
	f"query.text = '' OR {NAMED} OR address ~ query.pattern OR type::text = ANY(query.types)"
	f" OR {STATE} = ANY(query.states) OR (translate(query.text, '0123456789:', '') = '' AND {DURATION} ~ query.pattern)"
)
"""Une colonne du tableau des sonores montre le texte. La durée, longue à écrire, ne se compare qu'à des chiffres et des
deux-points."""

FOUND = {
	None: " UNION ALL ".join(
		[_named(1, "event", "events"), _named(2, "sequence", "sequences"), _named(3, "bank", "banks"), _sounds(NAMED)]
	),
	"sound": _sounds(SHOWN),
}
"""Ce qui répond au texte, selon le genre cherché ; None, tous. Jamais un élément supprimé
(https://github.com/dascritch/machincast/issues/267)."""
NATURAL = {None: "rank, lower(name), id", "sound": "artist NULLS LAST, title, id"}
"""L'ordre d'avant tout clic sur un titre, selon le genre cherché ; il départage aussi les lignes égales d'un tri."""
SORTS = {
	Column.CATEGORY: "rank {direction}",
	Column.NAME: "lower(name) {direction}",
	Column.PUBLIC_NAME: "NULLIF(lower(public_name), '') {direction} NULLS LAST",
	Column.ANOMALY: f"{ANOMALY} {{direction}}",
	Column.ARTIST: "lower(COALESCE(artist, '')) COLLATE \"C\" {direction}",
	Column.TITLE: "lower(COALESCE(title, '')) COLLATE \"C\" {direction}",
	Column.TYPE: "array_position(ranked_types, type) {direction}",
	Column.STATE: f"array_position(ranked_states, {STATE}) {{direction}} NULLS LAST",
	Column.DURATION: (
		"CASE WHEN type = 'stream' THEN 2 WHEN duration IS NULL THEN 1 ELSE 0 END {direction}, duration {direction}"
	),
	Column.ADDRESS: 'lower(address) COLLATE "C" {direction}',
}
"""Le tri de chaque colonne. Un élément sans nom public ou sans état reste à la fin ; un fichier pas encore mesuré vient
après les durées connues, et un stream, sans fin, en dernier (https://github.com/dascritch/machincast/issues/302)."""
DIRECTIONS = {False: "ASC", True: "DESC"}

FIELDS = (
	"category, id, name, COALESCE(public_name, ''), COALESCE(artist, ''), COALESCE(title, ''), COALESCE(type, ''),"
	" COALESCE(state, ''), audit_requested, duration, COALESCE(address, ''), total, anomalies"
)
"""Les champs de search_repository.Found, dans leur ordre, puis les deux comptes (COUNTS)."""
COUNTS = f"(SELECT count(*) AS total, count(*) FILTER (WHERE {ANOMALY}) AS anomalies FROM found) counts"


def _searched(criteria: Criteria) -> str:
	"""Le début des deux requêtes : les valeurs, puis ce qui répond au texte, gardé pour ne le chercher qu'une fois. Sans
	texte tout répond, et tout garder coûterait plus que de le relire."""
	kept = "MATERIALIZED"
	if criteria.text == "":
		kept = "NOT MATERIALIZED"
	return f"WITH query AS ({QUERY}), found AS {kept} ({FOUND[criteria.category]})"


def _order(criteria: Criteria) -> str:
	"""La colonne choisie, puis l'ordre d'avant tout clic."""
	natural = NATURAL[criteria.category]
	if criteria.sort is None:
		return natural
	chosen = SORTS[criteria.sort].format(direction=DIRECTIONS[criteria.descending])
	return f"{chosen}, {natural}"


def first_page(connection: Connection, criteria: Criteria, values: list[object], limit: int | None) -> list[TupleRow]:
	"""Les premiers éléments trouvés ; values, celles de QUERY."""
	return connection.execute(
		f"{_searched(criteria)} SELECT {FIELDS} FROM found CROSS JOIN query CROSS JOIN {COUNTS}"
		f" ORDER BY {_order(criteria)} LIMIT %s",
		[*values, limit],
	).fetchall()


def page_after(
	connection: Connection, criteria: Criteria, values: list[object], limit: int | None, after: After
) -> list[TupleRow]:
	"""Les éléments qui suivent after dans ce qui se trouve aujourd'hui, pas au rang qu'il avait
	(https://github.com/dascritch/machincast/issues/567) : un élément ajouté ou retiré avant lui ne fait ni répéter ni
	sauter de ligne. S'il ne se trouve plus, ils suivent autant d'éléments qu'il y en a de lus."""
	return connection.execute(
		f"{_searched(criteria)}, ordered AS (SELECT found.*, row_number() OVER (ORDER BY {_order(criteria)}) AS place"
		" FROM found CROSS JOIN query)"
		f" SELECT {FIELDS} FROM ordered CROSS JOIN {COUNTS}"
		" WHERE place > COALESCE((SELECT place FROM ordered WHERE category = %s AND id = %s), %s)"
		" ORDER BY place LIMIT %s",
		[*values, after.category, after.identifier, after.read, limit],
	).fetchall()


def count_sounds(connection: Connection) -> int:
	line = connection.execute("SELECT count(*) FROM sounds WHERE deleted_at IS NULL").fetchone()
	assert line is not None
	return int(line[0])
