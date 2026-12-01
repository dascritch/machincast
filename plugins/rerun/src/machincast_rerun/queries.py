"""Les requêtes des rediffusions, dans Machin interface (https://github.com/dascritch/machincast/issues/664) : au rôle
de l'interface, sur les événements, la colonne properties sous la seule clé du plugin."""

import json
from datetime import datetime
from typing import Any

import psycopg
from psycopg.rows import TupleRow

Connection = psycopg.Connection[TupleRow]


def properties(connection: Connection, event: int) -> dict[str, Any]:
	"""Les propriétés de l'événement ; aucune s'il est absent."""
	found = connection.execute("SELECT properties FROM events WHERE id = %s", (event,)).fetchone()
	if (found is None) or (not isinstance(found[0], dict)):
		return {}
	return found[0]


def source(connection: Connection, event: int) -> TupleRow | None:
	"""Ce qu'une rediffusion prend de sa source : son nom interne, sa priorité, son début, sa fin et ses jours."""
	return connection.execute(
		"SELECT internal_name, priority::text, starts_at, ends_at, recurrence_days::text[] FROM events"
		" WHERE id = %s AND deleted_at IS NULL",
		(event,),
	).fetchone()


def reruns(connection: Connection, source_event: int) -> list[TupleRow]:
	"""Les rediffusions non supprimées d'un événement : identifiant, début, jours et réglages, par identifiant."""
	return connection.execute(
		"SELECT id, starts_at, recurrence_days::text[], properties -> 'rerun' FROM events"
		" WHERE deleted_at IS NULL AND properties -> 'rerun' ->> 'source' = %s::text ORDER BY id",
		(source_event,),
	).fetchall()


def all_reruns(connection: Connection) -> list[TupleRow]:
	"""Toutes les rediffusions non supprimées, avec le nom interne de leur source : identifiant, réglages, nom."""
	return connection.execute(
		"SELECT r.id, r.properties -> 'rerun', s.internal_name FROM events r"
		" LEFT JOIN events s ON s.id::text = r.properties -> 'rerun' ->> 'source'"
		" WHERE r.deleted_at IS NULL AND r.properties ? 'rerun' ORDER BY r.id"
	).fetchall()


def name_taken(connection: Connection, name: str, event: int | None) -> bool:
	"""Un autre événement, non supprimé, porte ce nom interne."""
	found = connection.execute(
		"SELECT 1 FROM events WHERE internal_name = %s AND deleted_at IS NULL AND id IS DISTINCT FROM %s",
		(name, event),
	).fetchone()
	return found is not None


def create(
	connection: Connection,
	name: str,
	priority: str,
	start: datetime,
	end: datetime | None,
	days: list[str],
	stored: dict[str, object],
) -> int:
	"""Une rediffusion, sans liste ni nom public : son identifiant."""
	found = connection.execute(
		"INSERT INTO events (internal_name, priority, starts_at, ends_at, recurrence_days, properties)"
		" VALUES (%s, %s, %s, %s, %s::weekday[], jsonb_build_object('rerun', %s::jsonb)) RETURNING id",
		(name, priority, start, end, days, json.dumps(stored)),
	).fetchone()
	assert found is not None
	return int(str(found[0]))


def update(
	connection: Connection,
	event: int,
	name: str,
	priority: str,
	start: datetime,
	end: datetime | None,
	days: list[str],
	stored: dict[str, object],
) -> None:
	"""Une rediffusion qui suit sa source, et sa ligne dans la fiche de la source, sans toucher aux autres propriétés."""
	connection.execute(
		"UPDATE events SET internal_name = %s, priority = %s, starts_at = %s, ends_at = %s,"
		" recurrence_days = %s::weekday[], properties = properties || jsonb_build_object('rerun', %s::jsonb)"
		" WHERE id = %s",
		(name, priority, start, end, days, json.dumps(stored), event),
	)


def delete(connection: Connection, event: int, instant: datetime) -> None:
	"""Une rediffusion retirée de la fiche de sa source est supprimée, comme depuis l'interface."""
	connection.execute("UPDATE events SET deleted_at = %s WHERE id = %s", (instant, event))
