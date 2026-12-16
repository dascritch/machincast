"""Requêtes de Machin prepare (https://github.com/dascritch/machincast/issues/372).

Elles créent ce que le scénario d'usage demande : banques, fils musicaux et événements de nuit, avec leurs réglages.
"""

import psycopg
from psycopg.rows import TupleRow
from psycopg.types.json import Jsonb

from machincast.prepare.scenarios import Bank

Connection = psycopg.Connection[TupleRow]

CREATED_FOR = "automatically_created_for"
"""La clé de properties où l'assistant marque ce qu'il crée : le nom canonique, en anglais, de l'élément
(https://github.com/dascritch/machincast/issues/825)."""
LOUDNESS = "loudness_normalization"
"""La clé du plugin de normalisation du niveau, dans les properties d'une banque."""
CEILING = -1.0
"""La crête, en dBFS, que la sonie visée d'une banque ne dépasse jamais."""


def insert_bank(connection: Connection, name: str, bank: Bank) -> int:
	"""Crée la banque, aléatoire, à ce nom, avec ses réglages, marquée de son nom canonique ; son identifiant."""
	properties: dict[str, object] = {CREATED_FOR: bank.name}
	if bank.target is not None:
		properties[LOUDNESS] = {"target": bank.target, "ceiling": CEILING}
	created = connection.execute(
		"INSERT INTO banks (internal_name, mode, no_repeat, min_duration, max_duration, silence_detection, properties)"
		" VALUES (%s, 'random', %s, %s, %s, %s, %s) RETURNING id",
		(name, bank.no_repeat, bank.min_duration, bank.max_duration, bank.silence, Jsonb(properties)),
	).fetchall()
	return int(str(created[0][0]))


def insert_background_programming(connection: Connection, name: str, created_for: str, *, station_id: bool) -> int:
	"""Un fil musical permanent et vide, à ce nom, marqué de son nom canonique, avec le station ID régulier si
	station_id ; son identifiant."""
	properties: dict[str, object] = {CREATED_FOR: created_for}
	if station_id:
		properties["timely_station_id"] = True
	created = connection.execute(
		"INSERT INTO events (internal_name, priority, properties) VALUES (%s, 'background_programming', %s)"
		" RETURNING id",
		(name, Jsonb(properties)),
	).fetchall()
	return int(str(created[0][0]))


def insert_night(connection: Connection, name: str, created_for: str, *, station_id: bool) -> int:
	"""Un événement de nuit vide, tous les jours de 22 h 30 à 6 h 30, à ce nom ; son identifiant."""
	properties: dict[str, object] = {CREATED_FOR: created_for}
	if station_id:
		properties["timely_station_id"] = True
	created = connection.execute(
		"INSERT INTO events (internal_name, priority, starts_at, ends_at, recurrence_days, properties)"
		" VALUES (%s, 'show', current_date + time '22:30', current_date + interval '1 day' + time '06:30',"
		" '{monday,tuesday,wednesday,thursday,friday,saturday,sunday}', %s) RETURNING id",
		(name, Jsonb(properties)),
	).fetchall()
	return int(str(created[0][0]))


def add_bank_item(connection: Connection, event: int, position: int, bank: int) -> None:
	connection.execute(
		"INSERT INTO event_items (event_id, position, bank_id) VALUES (%s, %s, %s)", (event, position, bank)
	)


def add_directory(connection: Connection, bank: int, directory: str) -> None:
	connection.execute("INSERT INTO bank_directories (bank_id, directory) VALUES (%s, %s)", (bank, directory))
