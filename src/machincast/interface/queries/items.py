"""Requêtes des listes d'éléments d'une séquence ou d'un événement (https://github.com/dascritch/machincast/issues/442).

Les tables et les colonnes viennent de LISTS et de TABLES : des constantes du code, jamais une saisie."""

from collections.abc import Callable
from dataclasses import dataclass

import psycopg
from psycopg.rows import TupleRow, args_row, scalar_row

from machincast.interface.elements_repository import (
	ListedBank,
	ListedElement,
	ListedFeed,
	ListedSequence,
	ListedSound,
)
from machincast.interface.items_repository import ItemPage, ListItem

Connection = psycopg.Connection[TupleRow]


@dataclass(frozen=True)
class ItemTable:
	"""Où se range la liste d'une séquence ou d'un événement."""

	name: str
	parent: str
	"""La colonne qui désigne la séquence ou l'événement."""
	columns: dict[str, str]
	"""La colonne de chaque genre d'élément : jamais une séquence dans une séquence."""


LISTS = {
	"sequence": ItemTable("sequence_items", "sequence_id", {"sound": "sound_id", "bank": "bank_id"}),
	"event": ItemTable("event_items", "event_id", {"sound": "sound_id", "bank": "bank_id", "sequence": "sequence_id"}),
}
TABLES = {"sound": "sounds", "bank": "banks", "sequence": "sequences"}
LISTED_SOUND = "SELECT s.id, s.artist, s.title, s.location, s.address FROM located_sounds s"
LISTED = {
	"sound": f"{LISTED_SOUND} WHERE s.id = ANY(%s)",
	"bank": "SELECT b.id, b.internal_name, b.mode::text, b.no_repeat FROM banks b WHERE b.id = ANY(%s)",
	"sequence": (
		"SELECT q.id, q.internal_name, (SELECT count(*) FROM sequence_items e WHERE e.sequence_id = q.id),"
		" (SELECT e.bank_id FROM sequence_items e WHERE e.sequence_id = q.id ORDER BY e.position LIMIT 1),"
		" (SELECT e.bank_id FROM sequence_items e WHERE e.sequence_id = q.id ORDER BY e.position DESC LIMIT 1)"
		" FROM sequences q WHERE q.id = ANY(%s)"
	),
}
"""Ce que montre la ligne d'un élément, lu par identifiants."""
BUILD: dict[str, Callable[..., ListedElement]] = {"sound": ListedSound, "bank": ListedBank, "sequence": ListedSequence}
OFFERED = (
	"SELECT kind FROM (VALUES"
	" ('sound', EXISTS (SELECT 1 FROM sounds WHERE deleted_at IS NULL)),"
	" ('bank', EXISTS (SELECT 1 FROM banks WHERE deleted_at IS NULL)),"
	" ('sequence', EXISTS (SELECT 1 FROM sequences WHERE deleted_at IS NULL)),"
	" ('feed', EXISTS (SELECT 1 FROM feeds))) AS found (kind, any_of_it) WHERE any_of_it"
)
"""Ce que les choix d'éléments proposeraient : des sonores, des banques, des séquences, des feeds, comme leurs listes
(machincast.interface.lists, https://github.com/dascritch/machincast/issues/737)."""


# ─── La liste ──────────────────────────────────────────────


def page(connection: Connection, category: str, parent: int, after: int, limit: int | None) -> ItemPage:
	"""Les lignes qui suivent la position ; une de plus que la limite dit qu'il en reste."""
	table = LISTS[category]
	kinds = " ".join(f"WHEN e.{column} IS NOT NULL THEN '{kind}'" for kind, column in table.columns.items())
	elements = ", ".join(f"e.{column}" for column in table.columns.values())
	lines = connection.execute(
		f"SELECT e.position, e.id, CASE {kinds} END, COALESCE({elements}) FROM {table.name} e"
		f" WHERE e.{table.parent} = %s AND e.position > %s ORDER BY e.position LIMIT %s::int + 1",
		(parent, after, limit),
	).fetchall()
	items = [ListItem(*line) for _position, *line in lines[:limit]]
	if len(lines) == len(items):
		return ItemPage(items)
	last = lines[len(items) - 1][0]
	left, stream_left = _tail(connection, table, parent, last)
	return ItemPage(items, last, left, stream_left)


def _tail(connection: Connection, table: ItemTable, parent: int, after: int) -> tuple[int, bool]:
	"""Le nombre de lignes qui restent après cette position, et si l'une est un stream."""
	found = connection.execute(
		f"SELECT count(*), COALESCE(bool_or(s.type = 'stream'), false) FROM {table.name} e"
		f" LEFT JOIN sounds s ON s.id = e.sound_id WHERE e.{table.parent} = %s AND e.position > %s",
		(parent, after),
	).fetchone()
	assert found is not None
	return found[0], found[1]


def replace(connection: Connection, category: str, parent: int, items: list[ListItem]) -> None:
	"""L'unicité des positions n'est vérifiée qu'en fin de transaction. Une requête pour les lignes gardées, une par genre
	pour les nouvelles, quel que soit leur nombre (https://github.com/dascritch/machincast/issues/383). La position d'une
	ligne est son rang dans la liste ; une ligne sans identifiant est nouvelle."""
	table = LISTS[category]
	lines = [item.line for item in items]
	kinds = [item.category for item in items]
	elements = [item.element for item in items]
	connection.execute(
		f"DELETE FROM {table.name} WHERE {table.parent} = %s AND NOT (id = ANY(array_remove(%s::bigint[], NULL)))",
		(parent, lines),
	)
	connection.execute(
		f"UPDATE {table.name} e SET position = v.position FROM unnest(%s::bigint[]) WITH ORDINALITY AS v(id, position)"
		f" WHERE e.id = v.id AND e.{table.parent} = %s",
		(lines, parent),
	)
	for kind, column in table.columns.items():
		connection.execute(
			f"INSERT INTO {table.name} ({table.parent}, position, {column}) SELECT %s, v.position, v.element"
			" FROM unnest(%s::bigint[], %s::text[], %s::bigint[]) WITH ORDINALITY AS v(line, kind, element, position)"
			" WHERE v.line IS NULL AND v.kind = %s",
			(parent, lines, kinds, elements, kind),
		)


# ─── Ce qu'on y met ────────────────────────────────────────


def listed(connection: Connection, category: str, identifiers: list[int]) -> list[ListedElement]:
	"""Ce que montre la ligne de chaque élément de ce genre."""
	rows = connection.cursor(row_factory=args_row(BUILD[category]))
	return rows.execute(LISTED[category], (identifiers,)).fetchall()


def sounds_per_file(connection: Connection, files: list[str]) -> list[ListedSound]:
	rows = connection.cursor(row_factory=args_row(ListedSound))
	return rows.execute(f"{LISTED_SOUND} WHERE s.location = ANY(%s)", (files,)).fetchall()


def existing(connection: Connection, category: str, identifiers: list[int]) -> set[int]:
	"""Ceux de ces éléments d'un genre qui sont en base."""
	rows = connection.cursor(row_factory=scalar_row)
	return set(rows.execute(f"SELECT id FROM {TABLES[category]} WHERE id = ANY(%s)", (identifiers,)))


def listed_feed(connection: Connection, feed: int) -> ListedFeed | None:
	"""Le feed, et le stream qui le suit, le premier par titre ; None s'il est absent."""
	rows = connection.cursor(row_factory=args_row(ListedFeed))
	return rows.execute(
		"SELECT f.name, f.url, (SELECT s.id FROM sounds s WHERE s.feed_id = f.id AND s.deleted_at IS NULL"
		" ORDER BY s.title, s.id LIMIT 1) FROM feeds f WHERE f.id = %s",
		(feed,),
	).fetchone()


def create_feed_stream(connection: Connection, feed: int, name: str) -> int:
	"""Le stream actif de ce feed, titré du nom du feed."""
	line = connection.execute(
		"INSERT INTO sounds (type, feed_id, title, state) VALUES ('stream', %s, %s, 'active') RETURNING id",
		(feed, name),
	).fetchone()
	assert line is not None
	return int(str(line[0]))


def no_repeat_banks(connection: Connection) -> dict[int, str]:
	"""Les banques « ne pas répéter », par identifiant, avec leur nom."""
	return dict(connection.execute("SELECT id, internal_name FROM banks WHERE no_repeat").fetchall())


def offered(connection: Connection) -> frozenset[str]:
	"""Les genres dont il y a de quoi ajouter à une liste."""
	return frozenset(connection.cursor(row_factory=scalar_row).execute(OFFERED))
