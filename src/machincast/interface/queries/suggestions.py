"""Requêtes des suggestions de premier lancement (https://github.com/dascritch/machincast/issues/442)."""

import psycopg
from psycopg.rows import TupleRow
from psycopg.types.json import Jsonb

Connection = psycopg.Connection[TupleRow]

CREATED_FOR = "automatically_created_for"
"""La clé de properties où l'assistant marque ce qu'il crée : le nom canonique, en anglais, de l'élément
(https://github.com/dascritch/machincast/issues/825)."""


def has_background_programming(connection: Connection) -> bool:
	"""Un fil musical existe, non supprimé."""
	found = connection.execute(
		"SELECT 1 FROM events WHERE priority = 'background_programming' AND deleted_at IS NULL LIMIT 1"
	).fetchone()
	return found is not None


def banks(connection: Connection) -> list[tuple[int, str, str | None]]:
	"""Les banques non supprimées, par identifiant : l'identifiant, le nom et le nom canonique que l'assistant y a
	marqué à sa création (https://github.com/dascritch/machincast/issues/825), None sans marque."""
	found = []
	for identifier, name, created_for in connection.execute(
		"SELECT id, internal_name, properties ->> 'automatically_created_for' FROM banks"
		" WHERE deleted_at IS NULL ORDER BY id"
	):
		mark = None
		if created_for is not None:
			mark = str(created_for)
		found.append((int(str(identifier)), str(name), mark))
	return found


def insert_bank(
	connection: Connection,
	name: str,
	mode: str,
	*,
	no_repeat: bool,
	max_duration: object,
	rule: str,
	created_for: str,
) -> int:
	"""Crée une banque suggérée, sans crossfade propre, marquée du nom canonique, en anglais, qu'elle remplace ; son
	identifiant."""
	created = connection.execute(
		"INSERT INTO banks (internal_name, mode, no_repeat, max_duration, crossfade_start_rule,"
		" crossfade_start, crossfade_end_rule, crossfade_end, properties)"
		" VALUES (%s, %s, %s, %s, %s, '0 s', %s, '0 s', %s) RETURNING id",
		(name, mode, no_repeat, max_duration, rule, rule, Jsonb({CREATED_FOR: created_for})),
	).fetchone()
	assert created is not None
	return int(str(created[0]))


def empty_background_programming(connection: Connection) -> int | None:
	"""Le premier fil musical sans élément, par nom ; None s'il n'y en a pas."""
	empty = connection.execute(
		"SELECT e.id FROM events e WHERE e.priority = 'background_programming' AND e.deleted_at IS NULL"
		" AND NOT EXISTS (SELECT 1 FROM event_items x WHERE x.event_id = e.id)"
		" ORDER BY e.internal_name LIMIT 1"
	).fetchone()
	if empty is None:
		return None
	return int(str(empty[0]))


def add_bank_item(connection: Connection, event: int, position: int, bank: int) -> None:
	connection.execute(
		"INSERT INTO event_items (event_id, position, bank_id) VALUES (%s, %s, %s)", (event, position, bank)
	)
