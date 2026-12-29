"""Suite de contrat du port de la suppression d'un élément (https://github.com/dascritch/machincast/issues/1159).

Une seule suite, jouée sur les deux adaptateurs, pour chaque genre d'élément : la doublure et l'adaptateur PostgreSQL, sous
le rôle de l'interface.
"""

from collections.abc import Callable, Iterator
from dataclasses import replace
from datetime import UTC, datetime
from typing import Any

import psycopg
import pytest

from machincast.interface.deletion_postgres import PostgresDeletion
from machincast.interface.deletion_repository import (
	BankDirectory,
	Container,
	DeletionRepository,
	SoundNames,
	StoredDeletion,
)
from machincast.plugins.repository import Unreachable
from tests.contrat.databases import as_interface, contract_database
from tests.doubles.deletion import InMemoryDeletion

ELEMENT, OTHER, UNTITLED, ABSENT = 900_001, 900_002, 900_003, 900_009
"""De chaque genre, l'élément que désignent les autres, et un second ; et un stream sans titre."""
INSTANT = datetime(2026, 12, 29, 9, tzinfo=UTC)
CATEGORIES = ("sound", "bank", "sequence", "event", "feed")
STORED = {
	"sound": StoredDeletion(
		"",
		SoundNames("Les Gaufres", "Neige", "/srv/titres/neige.flac", None),
		[Container("bank", "Titres", True), Container("sequence", "Habillage", False)],
		[BankDirectory("Jingles", "/srv/jingles"), BankDirectory("Titres", "/srv/titres")],
	),
	"bank": StoredDeletion(
		"Titres",
		containers=[Container("sequence", "Habillage", False), Container("event", "Matinale", False)],
		directories=[BankDirectory("Titres", "/srv/titres")],
	),
	"sequence": StoredDeletion("Habillage", containers=[Container("event", "Matinale", False)]),
	"event": StoredDeletion("Matinale", streams=["Direct", "https://flux.example"]),
	"feed": StoredDeletion("Infos", streams=["Direct", "https://flux.example"]),
}
"""Le second stream n'a pas de titre : l'adresse de son feed le nomme."""
TAKEN = {"sound": "/srv/titres/neige.flac", "bank": "Titres", "sequence": "Habillage", "event": "Matinale"}

type Case = tuple[str, DeletionRepository, Callable[[], None], Callable[[], None]]
"""Le genre ; l'adaptateur, à l'élément ELEMENT de STORED ; de quoi faire reprendre son nom, ou son emplacement, une fois
supprimé ; et de quoi perdre la base."""


def _fill(owner: psycopg.Connection[Any]) -> None:
	owner.execute(
		"INSERT INTO events (id, internal_name, priority) OVERRIDING SYSTEM VALUE VALUES (%s, 'Matinale', 'fallback')",
		(ELEMENT,),
	)
	owner.execute(
		"INSERT INTO feeds (id, name, url) OVERRIDING SYSTEM VALUE VALUES (%s, 'Infos', 'https://flux.example')",
		(ELEMENT,),
	)
	owner.execute(
		"INSERT INTO sounds (id, type, artist, title, location, feed_id, fallback_event_id) OVERRIDING SYSTEM VALUE VALUES"
		" (%s, 'file', 'Les Gaufres', 'Neige', '/srv/titres/neige.flac', NULL, NULL),"
		" (%s, 'stream', NULL, 'Direct', NULL, %s, %s), (%s, 'stream', NULL, NULL, NULL, %s, %s)",
		(ELEMENT, OTHER, ELEMENT, ELEMENT, UNTITLED, ELEMENT, ELEMENT),
	)
	owner.execute(
		"INSERT INTO banks (id, internal_name, mode) OVERRIDING SYSTEM VALUE"
		" VALUES (%s, 'Titres', 'random'), (%s, 'Jingles', 'random')",
		(ELEMENT, OTHER),
	)
	owner.execute(
		"INSERT INTO bank_directories (bank_id, directory) VALUES (%s, '/srv/titres'), (%s, '/srv/jingles')",
		(ELEMENT, OTHER),
	)
	owner.execute(
		"INSERT INTO sequences (id, internal_name) OVERRIDING SYSTEM VALUE VALUES (%s, 'Habillage')", (ELEMENT,)
	)
	owner.execute("INSERT INTO bank_sounds (bank_id, sound_id, position) VALUES (%s, %s, 1)", (ELEMENT, ELEMENT))
	owner.execute(
		"INSERT INTO sequence_items (sequence_id, position, sound_id, bank_id) VALUES (%s, 1, %s, NULL), (%s, 2, NULL, %s)",
		(ELEMENT, ELEMENT, ELEMENT, ELEMENT),
	)
	owner.execute(
		"INSERT INTO event_items (event_id, position, bank_id, sequence_id) VALUES (%s, 1, %s, NULL), (%s, 2, NULL, %s)",
		(ELEMENT, ELEMENT, ELEMENT, ELEMENT),
	)


TAKING = {
	"sound": "INSERT INTO sounds (type, location) VALUES ('file', %s)",
	"bank": "INSERT INTO banks (internal_name, mode) VALUES (%s, 'random')",
	"sequence": "INSERT INTO sequences (internal_name) VALUES (%s)",
	"event": "INSERT INTO events (internal_name, priority) VALUES (%s, 'fallback')",
}


@pytest.fixture
def postgresql(request: pytest.FixtureRequest, category: str) -> Iterator[Case]:
	connect = contract_database(request)
	with connect() as owner, as_interface(connect) as writer:
		_fill(owner)
		owner.commit()

		def take() -> None:
			owner.execute(TAKING[category], (TAKEN[category],))
			owner.commit()

		yield category, PostgresDeletion(writer, category), take, writer.close


@pytest.fixture
def memory(category: str) -> Case:
	repository = InMemoryDeletion(deferred=category != "feed")
	repository.elements[ELEMENT] = STORED[category]

	def take() -> None:
		repository.taken[ELEMENT] = TAKEN[category]

	def lose() -> None:
		repository.error = "connexion perdue"

	return category, repository, take, lose


@pytest.fixture(params=CATEGORIES)
def category(request: pytest.FixtureRequest) -> str:
	return str(request.param)


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest, category: str) -> Case:
	"""Le genre se demande ici : pytest ne multiplie les essais que par ce qu'un test demande sans détour."""
	found: Case = request.getfixturevalue(request.param)
	return found


def test_an_element_says_its_name_and_what_depends_on_it(case: Case) -> None:
	category, deletion, _take, _lose = case
	assert deletion.stored(ELEMENT) == STORED[category]
	assert deletion.stored(ABSENT) is None


def test_deleted_an_element_leaves_its_lists_and_a_feed_the_database(case: Case) -> None:
	category, deletion, _take, _lose = case
	if (category == "feed") and (isinstance(deletion, PostgresDeletion)):
		# Un stream qui le suit retient le feed : l'écran ne demande pas sa suppression.
		deletion.connection.execute(
			"UPDATE sounds SET feed_id = NULL, stream_url = 'https://autre.example' WHERE type = 'stream'"
		)
		deletion.connection.commit()
	assert deletion.deleted_at(ELEMENT) is None
	deletion.delete(ELEMENT, INSTANT)
	if category == "feed":
		assert (deletion.stored(ELEMENT), deletion.deleted_at(ELEMENT)) == (None, None)
		return
	assert deletion.deleted_at(ELEMENT) == INSTANT
	found = deletion.stored(ELEMENT)
	assert found is not None
	assert replace(found, streams=[]) == replace(STORED[category], containers=[], streams=[])


def test_a_restored_element_says_first_whether_another_took_its_place(case: Case) -> None:
	category, deletion, take, _lose = case
	if category == "feed":
		return
	deletion.delete(ELEMENT, INSTANT)
	assert deletion.taken_by(ELEMENT) is None
	take()
	assert deletion.taken_by(ELEMENT) == TAKEN[category]


def test_a_restored_element_is_no_longer_deleted(case: Case) -> None:
	category, deletion, _take, _lose = case
	if category == "feed":
		return
	deletion.delete(ELEMENT, INSTANT)
	deletion.restore(ELEMENT)
	assert deletion.deleted_at(ELEMENT) is None
	found = deletion.stored(ELEMENT)
	assert found is not None
	assert found.containers == []


def test_a_lost_database_is_unreachable(case: Case) -> None:
	category, deletion, _take, lose = case
	lose()
	operations: list[Callable[[], object]] = [
		lambda: deletion.stored(ELEMENT),
		lambda: deletion.delete(ELEMENT, INSTANT),
		lambda: deletion.taken_by(ELEMENT),
		lambda: deletion.restore(ELEMENT),
	]
	if category != "feed":
		operations.append(lambda: deletion.deleted_at(ELEMENT))
	for operation in operations:
		with pytest.raises(Unreachable):
			operation()
