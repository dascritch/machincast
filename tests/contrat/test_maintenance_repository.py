"""Suite de contrat des ports des fenêtres du menu « Maintenance » (https://github.com/dascritch/machincast/issues/1159).

Une seule suite, jouée sur les deux adaptateurs : la doublure et PostgresMaintenance, sous le rôle de l'interface.
"""

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Protocol

import pytest

from machincast.interface.maintenance_postgres import PostgresMaintenance
from machincast.interface.maintenance_repository import (
	DeletedElement,
	DeletedElementsRepository,
	ExternalBackupRepository,
	IndexedDirectory,
	IndexingStatusRepository,
	Status,
)
from machincast.plugins.repository import Unreachable
from tests.contrat.databases import Connection, as_interface, contract_database
from tests.doubles.maintenance import InMemoryMaintenance, Sound

START = datetime(2026, 12, 28, 10, 0, tzinfo=UTC)
BEFORE, AFTER = START - timedelta(days=1), START + timedelta(minutes=10)


class MaintenanceRepository(IndexingStatusRepository, ExternalBackupRepository, DeletedElementsRepository, Protocol):
	"""Les trois ports, que tient un même adaptateur."""


class Filled(Protocol):
	"""De quoi peupler ce que lit un adaptateur, puis l'empêcher de le lire."""

	repository: MaintenanceRepository

	def start(self, moment: datetime, message: str) -> None: ...
	def bank(self, name: str, *directories: str, deleted: bool = False) -> None: ...
	def scan(self, directory: str, moment: datetime) -> None: ...
	def sound(self, sound: Sound) -> None: ...
	def delete(self, element: DeletedElement) -> None: ...
	def lose(self) -> None: ...


class Memory:
	def __init__(self) -> None:
		self.repository = InMemoryMaintenance()

	def start(self, moment: datetime, message: str) -> None:
		if message.startswith("Machin_indexer "):
			self.repository.started_at = moment

	def bank(self, name: str, *directories: str, deleted: bool = False) -> None:
		if not deleted:
			self.repository.banks[name] = list(directories)

	def scan(self, directory: str, moment: datetime) -> None:
		self.repository.scans[directory] = moment

	def sound(self, sound: Sound) -> None:
		self.repository.sounds.append(sound)

	def delete(self, element: DeletedElement) -> None:
		self.repository.deleted.append(element)

	def lose(self) -> None:
		self.repository.error = "connexion perdue"


TABLES = {"event": "events", "sequence": "sequences", "bank": "banks"}
MORE = {
	"event": ("priority", "'background_programming'"),
	"sequence": ("public_name", "NULL"),
	"bank": ("mode", "'random'"),
}


@dataclass
class Postgres:
	owner: Connection
	reader: Connection

	def __post_init__(self) -> None:
		self.repository = PostgresMaintenance(self.reader)

	def start(self, moment: datetime, message: str) -> None:
		self._write(
			"INSERT INTO log (logged_at, level, kind, message) VALUES (%s, 'info', 'start', %s)", moment, message
		)

	def bank(self, name: str, *directories: str, deleted: bool = False) -> None:
		self._write(
			"INSERT INTO banks (internal_name, mode, deleted_at) VALUES (%s, 'random', CASE WHEN %s THEN now() END)",
			name,
			deleted,
		)
		for directory in directories:
			self._write(
				"INSERT INTO bank_directories (bank_id, directory) SELECT id, %s FROM banks WHERE internal_name = %s",
				directory,
				name,
			)

	def scan(self, directory: str, moment: datetime) -> None:
		self._write("UPDATE bank_directories SET scanned_at = %s WHERE directory = %s", moment, directory)

	def sound(self, sound: Sound) -> None:
		if sound.stream:
			self._write("INSERT INTO sounds (type, stream_url) VALUES ('stream', 'https://exemple.org/flux')")
			return
		self._write(
			"INSERT INTO sounds (type, location, checked_at, audited_at, audit_threshold, deleted_at)"
			" VALUES ('file', '/srv/' || gen_random_uuid(), CASE WHEN %s THEN now() END, CASE WHEN %s THEN now() END,"
			" CASE WHEN %s THEN -60 END, CASE WHEN %s THEN now() END)",
			sound.checked,
			sound.audited,
			sound.audited,
			sound.deleted,
		)

	def delete(self, element: DeletedElement) -> None:
		if element.category == "sound":
			self._write(
				"INSERT INTO sounds (id, type, location, title, deleted_at) OVERRIDING SYSTEM VALUE"
				" VALUES (%s, 'file', %s, %s, %s)",
				element.identifier,
				f"/srv/{element.identifier}.flac",
				element.name,
				element.deleted_at,
			)
			return
		column, value = MORE[element.category]
		self._write(
			f"INSERT INTO {TABLES[element.category]} (id, internal_name, deleted_at, {column}) OVERRIDING SYSTEM VALUE"
			f" VALUES (%s, %s, %s, {value})",
			element.identifier,
			element.name,
			element.deleted_at,
		)

	def lose(self) -> None:
		self.reader.close()

	def _write(self, query: str, *values: Any) -> None:
		self.owner.execute(query, values)


@pytest.fixture
def postgresql(request: pytest.FixtureRequest) -> Iterator[Postgres]:
	connect = contract_database(request)
	with connect() as owner, as_interface(connect) as reader:
		owner.autocommit = True
		yield Postgres(owner, reader)


@pytest.fixture
def memory() -> Memory:
	return Memory()


@pytest.fixture(params=["memory", "postgresql"])
def filled(request: pytest.FixtureRequest) -> Filled:
	found: Filled = request.getfixturevalue(request.param)
	return found


# ─── Statut des indexations ────────────────────────────────


def test_an_empty_database_has_nothing_to_index(filled: Filled) -> None:
	assert filled.repository.status() == Status(None, 0, 0, 0, 0, 0)


def test_a_shared_directory_counts_once_and_is_scanned_since_the_last_start(filled: Filled) -> None:
	filled.bank("Jingles", "/sons/jingles", "/sons/communs")
	filled.bank("Pubs", "/sons/pubs", "/sons/communs")
	filled.start(START, "Machin_indexer 0.9.0, pid 1234")
	filled.start(AFTER, "Machin_player 0.9.0, pid 5")
	filled.scan("/sons/jingles", AFTER)
	filled.scan("/sons/communs", AFTER)
	filled.scan("/sons/pubs", BEFORE)
	status = filled.repository.status()
	assert (status.started_at, status.directories, status.scanned, status.to_scan) == (START, 3, 2, 1)


def test_without_any_start_a_directory_scanned_once_is_scanned(filled: Filled) -> None:
	filled.bank("Pubs", "/sons/pubs", "/sons/jamais")
	filled.scan("/sons/pubs", BEFORE)
	status = filled.repository.status()
	assert (status.started_at, status.scanned, status.to_scan) == (None, 1, 1)


def test_sounds_are_not_indexed_quickly_indexed_or_audited(filled: Filled) -> None:
	for sound in (Sound(), Sound(checked=True), Sound(checked=True), Sound(checked=True, audited=True)):
		filled.sound(sound)
	filled.sound(Sound(checked=True, deleted=True))
	filled.sound(Sound(stream=True))
	status = filled.repository.status()
	assert (status.sounds, status.not_indexed, status.summary, status.complete) == (4, 1, 2, 1)


# ─── Espace disque ─────────────────────────────────────────


def test_directories_come_with_their_bank_in_order(filled: Filled) -> None:
	filled.bank("Pubs", "/sons/pubs", "/sons/communs")
	filled.bank("jingles", "/sons/communs")
	filled.bank("Partie", "/sons/partis", deleted=True)
	assert filled.repository.directories() == [
		IndexedDirectory(Path("/sons/communs"), "jingles"),
		IndexedDirectory(Path("/sons/communs"), "Pubs"),
		IndexedDirectory(Path("/sons/pubs"), "Pubs"),
	]


# ─── Support externe ───────────────────────────────────────


def test_even_an_empty_database_has_a_size(filled: Filled) -> None:
	assert 1_000_000 < filled.repository.database_size() < 1_000_000_000


# ─── Éléments supprimés ────────────────────────────────────


def test_deleted_elements_come_from_the_latest(filled: Filled) -> None:
	elements = [
		DeletedElement("sound", 7, "Neige", BEFORE),
		DeletedElement("event", 3, "Matinale", AFTER),
		DeletedElement("sequence", 5, "Générique", START),
		DeletedElement("bank", 4, "Pubs", START),
	]
	for element in elements:
		filled.delete(element)
	filled.bank("Présente")
	assert filled.repository.deleted_elements() == [elements[1], elements[3], elements[2], elements[0]]


def test_a_deleted_stream_without_a_title_is_named_by_the_address_of_its_feed(postgresql: Postgres) -> None:
	postgresql.owner.execute(
		"INSERT INTO feeds (id, name, url) OVERRIDING SYSTEM VALUE VALUES (900001, 'Infos', 'https://flux.exemple')"
	)
	postgresql.owner.execute(
		"INSERT INTO sounds (id, type, feed_id, deleted_at) OVERRIDING SYSTEM VALUE VALUES (900002, 'stream', 900001, %s)",
		(AFTER,),
	)
	assert postgresql.repository.deleted_elements() == [DeletedElement("sound", 900_002, "https://flux.exemple", AFTER)]


# ─── Base injoignable ──────────────────────────────────────


@pytest.mark.parametrize("reading", ["status", "directories", "database_size", "deleted_elements"])
def test_a_lost_database_is_unreachable(filled: Filled, reading: str) -> None:
	filled.lose()
	with pytest.raises(Unreachable):
		getattr(filled.repository, reading)()
