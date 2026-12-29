"""Requêtes de la suppression et de la restauration d'un élément (machincast.interface.deletion,
https://github.com/dascritch/machincast/issues/267, https://github.com/dascritch/machincast/issues/583).

Les tables et les colonnes viennent d'ELEMENTS et de LISTS : des constantes du code, jamais une saisie ; une valeur
passe toujours en paramètre. Sans transaction : l'appelant l'ouvre.
"""

from dataclasses import dataclass
from datetime import datetime

import psycopg
from psycopg.rows import TupleRow, scalar_row

from machincast.interface.deletion_repository import BankDirectory, Container, SoundNames, StoredDeletion
from machincast.interface.maintenance_repository import DeletedElement
from machincast.interface.queries.events import STREAMS_WITH_FALLBACK

Connection = psycopg.Connection[TupleRow]


@dataclass(frozen=True)
class Element:
	"""Où se range un genre d'élément."""

	table: str
	column: str = ""
	"""La colonne qui le désigne dans les listes qui le contiennent."""
	lists: tuple[str, ...] = ()
	"""Les genres des listes qui peuvent le contenir."""
	unique: str = "internal_name"
	"""La colonne que deux éléments non supprimés ne partagent pas : son nom, ou l'emplacement d'un sonore."""
	deferred: bool = True
	"""Supprimé, il reste en base, marqué, jusqu'à sa péremption ; sinon, il quitte la base."""


@dataclass(frozen=True)
class Listing:
	"""Où se range la liste d'un genre d'élément."""

	table: str
	items: str
	parent: str
	"""La colonne de items qui désigne la liste."""


ELEMENTS = {
	"sound": Element("sounds", "sound_id", ("bank", "sequence", "event"), "location"),
	"bank": Element("banks", "bank_id", ("sequence", "event")),
	"sequence": Element("sequences", "sequence_id", ("event",)),
	"event": Element("events"),
	"feed": Element("feeds", unique="name", deferred=False),
}
LISTS = {
	"bank": Listing("banks", "bank_sounds", "bank_id"),
	"sequence": Listing("sequences", "sequence_items", "sequence_id"),
	"event": Listing("events", "event_items", "event_id"),
}


def stored(connection: Connection, category: str, identifier: int) -> StoredDeletion | None:
	"""Ce que la base dit de l'élément à supprimer ; None s'il n'y est plus."""
	if category == "sound":
		sound = _sound_names(connection, identifier)
		if sound is None:
			return None
		return StoredDeletion(
			"", sound, _containers(connection, category, identifier), directories=_directories(connection, None)
		)
	name = _name(connection, ELEMENTS[category], identifier)
	if name is None:
		return None
	if category == "bank":
		containers = _containers(connection, category, identifier)
		return StoredDeletion(name, containers=containers, directories=_directories(connection, identifier))
	if category == "sequence":
		return StoredDeletion(name, containers=_containers(connection, category, identifier))
	return StoredDeletion(name, streams=_streams(connection, category, identifier))


def _name(connection: Connection, element: Element, identifier: int) -> str | None:
	line = connection.execute(f"SELECT {element.unique} FROM {element.table} WHERE id = %s", (identifier,)).fetchone()
	if line is None:
		return None
	return str(line[0])


def _sound_names(connection: Connection, sound: int) -> SoundNames | None:
	line = connection.execute(
		"SELECT artist, title, location, stream_url FROM sounds WHERE id = %s", (sound,)
	).fetchone()
	if line is None:
		return None
	return SoundNames(*line)


def _containers(connection: Connection, category: str, identifier: int) -> list[Container]:
	"""Les listes qui contiennent l'élément, genre par genre, par nom, et si elles n'auront plus rien sans lui."""
	column = ELEMENTS[category].column
	found = []
	for kind in ELEMENTS[category].lists:
		listing = LISTS[kind]
		lines = connection.execute(
			f"SELECT c.internal_name, NOT EXISTS (SELECT 1 FROM {listing.items} x WHERE x.{listing.parent} = c.id"
			f" AND x.{column} IS DISTINCT FROM %s) FROM {listing.table} c WHERE EXISTS (SELECT 1 FROM {listing.items} x"
			f" WHERE x.{listing.parent} = c.id AND x.{column} = %s) ORDER BY c.internal_name, c.id",
			(identifier, identifier),
		).fetchall()
		found += [Container(kind, name, emptied) for name, emptied in lines]
	return found


def _directories(connection: Connection, bank: int | None) -> list[BankDirectory]:
	"""Les répertoires de cette banque, ou de toutes sans banque."""
	lines = connection.execute(
		"SELECT b.internal_name, r.directory FROM bank_directories r JOIN banks b ON b.id = r.bank_id"
		" WHERE (%s::bigint IS NULL) OR (b.id = %s) ORDER BY b.internal_name, r.directory",
		(bank, bank),
	).fetchall()
	return [BankDirectory(*line) for line in lines]


STREAMS = {
	"event": STREAMS_WITH_FALLBACK,
	"feed": (
		"SELECT COALESCE(s.title, m.url) FROM sounds s JOIN feeds m ON m.id = s.feed_id WHERE m.id = %s ORDER BY 1"
	),
}
"""Le nom des streams que l'événement secourt, ou qui suivent le feed."""


def _streams(connection: Connection, category: str, identifier: int) -> list[str]:
	rows = connection.cursor(row_factory=scalar_row)
	return rows.execute(STREAMS[category], (identifier,)).fetchall()


def delete(connection: Connection, category: str, identifier: int, instant: datetime) -> None:
	"""Retire l'élément des listes qui le contiennent, et le marque « supprimé » à cet instant ; un événement ne secourt
	plus aucun stream. Un feed quitte la base."""
	element = ELEMENTS[category]
	if not element.deferred:
		connection.execute(f"DELETE FROM {element.table} WHERE id = %s", (identifier,))
		return
	for kind in element.lists:
		connection.execute(f"DELETE FROM {LISTS[kind].items} WHERE {element.column} = %s", (identifier,))
	if category == "event":
		connection.execute("UPDATE sounds SET fallback_event_id = NULL WHERE fallback_event_id = %s", (identifier,))
	connection.execute(f"UPDATE {element.table} SET deleted_at = %s WHERE id = %s", (instant, identifier))


def deleted_at(connection: Connection, category: str, identifier: int) -> datetime | None:
	"""L'instant de la demande de suppression ; None pour un élément qui n'est pas supprimé, ou qui ne l'est jamais
	qu'en quittant la base."""
	element = ELEMENTS[category]
	if not element.deferred:
		return None
	line = connection.execute(f"SELECT deleted_at FROM {element.table} WHERE id = %s", (identifier,)).fetchone()
	if line is None:
		return None
	found: datetime | None = line[0]
	return found


def taken_by(connection: Connection, category: str, identifier: int) -> str | None:
	"""Le nom, ou l'emplacement, d'un autre élément non supprimé qui a repris celui de l'élément."""
	element = ELEMENTS[category]
	line = connection.execute(
		f"SELECT o.{element.unique} FROM {element.table} s JOIN {element.table} o ON o.{element.unique} = s.{element.unique}"
		" AND o.id <> s.id AND o.deleted_at IS NULL WHERE s.id = %s",
		(identifier,),
	).fetchone()
	if line is None:
		return None
	return str(line[0])


def deleted_elements(connection: Connection) -> list[DeletedElement]:
	"""Les événements, séquences, banques et sonores supprimés, pas encore effacés : genre, identifiant, nom et date de
	suppression, du plus récent au plus ancien (https://github.com/dascritch/machincast/issues/700)."""
	lines = connection.execute(
		"SELECT kind, id, name, deleted_at FROM targets WHERE deleted_at IS NOT NULL"
		" UNION ALL SELECT 'sound', id, COALESCE(NULLIF(title, ''), location, stream_url, ''), deleted_at FROM sounds"
		" WHERE deleted_at IS NOT NULL"
		" ORDER BY 4 DESC, 1, 2"
	)
	return [DeletedElement(*line) for line in lines.fetchall()]


def restore(connection: Connection, category: str, identifier: int) -> None:
	connection.execute(f"UPDATE {ELEMENTS[category].table} SET deleted_at = NULL WHERE id = %s", (identifier,))
