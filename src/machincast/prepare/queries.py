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


def insert_event(connection: Connection, name: str, priority: str, created_for: str, *, station_id: bool) -> int:
	"""Un événement vide, sans date, de cette priorité (fil musical ou secours), à ce nom, marqué de son nom canonique,
	avec le station ID régulier si station_id ; son identifiant."""
	properties: dict[str, object] = {CREATED_FOR: created_for}
	if station_id:
		properties["timely_station_id"] = True
	created = connection.execute(
		"INSERT INTO events (internal_name, priority, properties) VALUES (%s, %s::event_priority, %s) RETURNING id",
		(name, priority, Jsonb(properties)),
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


def add_stream(connection: Connection, event: int, position: int, name: str, url: str) -> None:
	"""Un feed à cette adresse, son stream actif, et ce stream comme élément de l'événement."""
	feed = connection.execute("INSERT INTO feeds (name, url) VALUES (%s, %s) RETURNING id", (name, url)).fetchall()
	sound = connection.execute(
		"INSERT INTO sounds (type, feed_id, title, state) VALUES ('stream', %s, %s, 'active') RETURNING id",
		(feed[0][0], name),
	).fetchall()
	connection.execute(
		"INSERT INTO event_items (event_id, position, sound_id) VALUES (%s, %s, %s)", (event, position, sound[0][0])
	)


def set_stream_fallback(connection: Connection, event: int, fallback: int) -> None:
	"""L'événement de secours quand un stream de la liste de l'événement est perdu."""
	connection.execute(
		"UPDATE events SET properties = properties || jsonb_build_object('stream_fallback_event', %s::bigint)"
		" WHERE id = %s",
		(fallback, event),
	)


def is_fresh(connection: Connection) -> bool:
	"""La base n'a ni banque, ni événement, ni sonore, ni séquence : une installation neuve."""
	found = connection.execute(
		"SELECT NOT EXISTS (SELECT 1 FROM banks) AND NOT EXISTS (SELECT 1 FROM events)"
		" AND NOT EXISTS (SELECT 1 FROM sounds) AND NOT EXISTS (SELECT 1 FROM sequences)"
	).fetchall()
	return bool(found[0][0])


def secret_scopes(connection: Connection) -> list[str]:
	"""Les portées des paramètres qui ont un secret chiffré."""
	found = connection.execute("SELECT DISTINCT scope FROM parameters WHERE secret IS NOT NULL ORDER BY 1").fetchall()
	return [str(scope) for (scope,) in found]


def recurring_events(connection: Connection) -> list[str]:
	"""Les noms des événements récurrents, non supprimés."""
	found = connection.execute(
		"SELECT internal_name FROM events WHERE deleted_at IS NULL AND cardinality(recurrence_days) > 0"
		" ORDER BY internal_name"
	).fetchall()
	return [str(name) for (name,) in found]


def banks_with_counts(connection: Connection) -> list[tuple[str, int]]:
	"""Les banques non supprimées et leur nombre de sonores actifs, sains et exploitables."""
	found = connection.execute(
		"SELECT b.internal_name, count(s.id) FILTER (WHERE s.state = 'active') FROM banks b"
		" LEFT JOIN bank_sounds bs ON bs.bank_id = b.id LEFT JOIN sounds s ON s.id = bs.sound_id"
		" WHERE b.deleted_at IS NULL GROUP BY b.id ORDER BY b.internal_name, b.id"
	).fetchall()
	return [(str(name), int(str(count))) for name, count in found]


def bank_directories(connection: Connection) -> list[tuple[str, str]]:
	"""Les répertoires des banques non supprimées : le nom de la banque, puis le répertoire."""
	found = connection.execute(
		"SELECT b.internal_name, d.directory FROM bank_directories d JOIN banks b ON b.id = d.bank_id"
		" WHERE b.deleted_at IS NULL ORDER BY b.internal_name, d.directory"
	).fetchall()
	return [(str(name), str(directory)) for name, directory in found]


def active_locations(connection: Connection, directory: str) -> list[str]:
	"""Les fichiers des sonores actifs de ce répertoire."""
	found = connection.execute(
		"SELECT location FROM sounds WHERE state = 'active' AND type = 'file' AND starts_with(location, %s || '/')",
		(directory,),
	).fetchall()
	return [str(location) for (location,) in found]


def relocate(connection: Connection, old: str, new: str) -> None:
	"""Le répertoire d'une banque change de place, avec l'emplacement de ses sonores : seule la base change, aucun
	fichier n'est touché."""
	connection.execute("UPDATE bank_directories SET directory = %s WHERE directory = %s", (new, old))
	connection.execute(
		"UPDATE sounds SET location = %s || substr(location, length(%s) + 1) WHERE starts_with(location, %s || '/')",
		(new, old, old),
	)
