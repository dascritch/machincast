"""Suite de contrat du port de la fiche d'une séquence (https://github.com/dascritch/machincast/issues/1159).

Une seule suite, jouée sur les deux adaptateurs : la doublure et l'adaptateur PostgreSQL, sous le rôle de l'interface.
"""

from collections.abc import Callable, Iterator

import pytest

from machincast.interface.insertions_repository import Named
from machincast.interface.sequences_postgres import PostgresSequences
from machincast.interface.sequences_repository import SequencesRepository, StoredSequence
from machincast.plugins.repository import Unreachable
from tests.contrat.databases import as_interface, contract_database
from tests.doubles.sequences import InMemorySequences

SEQUENCE, DELETED, ABSENT = 900_001, 900_002, 900_009
STORED = StoredSequence("Habillage", "Radio Tisane", None)
EVENTS = [Named(900_004, "Matinale"), Named(900_003, "Soirée")]

type Case = tuple[SequencesRepository, Callable[[], None]]
"""L'adaptateur, aux séquences « Habillage », que deux événements appellent, et « Ancienne », supprimée ; et de quoi perdre
la base."""


@pytest.fixture
def postgresql(request: pytest.FixtureRequest) -> Iterator[Case]:
	connect = contract_database(request)
	with connect() as owner, as_interface(connect) as writer:
		owner.execute(
			"INSERT INTO sequences (id, internal_name, public_name, deleted_at) OVERRIDING SYSTEM VALUE"
			" VALUES (%s, 'Habillage', 'Radio Tisane', NULL), (%s, 'Ancienne', NULL, now())",
			(SEQUENCE, DELETED),
		)
		for event in EVENTS:
			owner.execute(
				"INSERT INTO events (id, internal_name, priority) OVERRIDING SYSTEM VALUE VALUES (%s, %s, 'fallback')",
				(event.identifier, event.name),
			)
			# Appelée deux fois, elle n'est citée qu'une.
			owner.execute(
				"INSERT INTO event_items (event_id, position, sequence_id) VALUES (%s, 1, %s), (%s, 2, %s)",
				(event.identifier, SEQUENCE, event.identifier, SEQUENCE),
			)
		owner.commit()
		yield PostgresSequences(writer), writer.close


@pytest.fixture
def memory() -> Case:
	repository = InMemorySequences()
	repository.sequences = {SEQUENCE: STORED, DELETED: StoredSequence("Ancienne", None, None)}
	repository.deleted = {DELETED}
	repository.calling = {SEQUENCE: list(reversed(EVENTS))}

	def lose() -> None:
		repository.error = "connexion perdue"

	return repository, lose


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


def test_a_sequence_says_its_fields_and_the_events_that_call_it(case: Case) -> None:
	sequences, _lose = case
	assert (sequences.sequence(SEQUENCE), sequences.sequence(ABSENT)) == (STORED, None)
	assert (sequences.events_calling(SEQUENCE), sequences.events_calling(DELETED)) == (EVENTS, [])


@pytest.mark.parametrize("hides", [None, True, False])
def test_a_written_sequence_is_read_back(case: Case, hides: bool | None) -> None:
	sequences, _lose = case
	written = StoredSequence("Nuit", None, hides)
	assert sequences.sequence(sequences.insert(written)) == written
	changed = StoredSequence("Habillage du soir", None, hides)
	sequences.update(SEQUENCE, changed)
	assert sequences.sequence(SEQUENCE) == changed


def test_a_name_is_taken_by_another_sequence_that_is_not_deleted(case: Case) -> None:
	sequences, _lose = case
	assert sequences.name_taken("Habillage", None)
	assert not sequences.name_taken("Habillage", SEQUENCE)
	assert not sequences.name_taken("Ancienne", None)


def test_a_lost_database_is_unreachable(case: Case) -> None:
	sequences, lose = case
	lose()
	for operation in (
		lambda: sequences.sequence(SEQUENCE),
		lambda: sequences.events_calling(SEQUENCE),
		lambda: sequences.insert(STORED),
		lambda: sequences.update(SEQUENCE, STORED),
		lambda: sequences.name_taken("Habillage", None),
	):
		with pytest.raises(Unreachable):
			operation()
