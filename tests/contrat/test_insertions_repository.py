"""Suite de contrat du port du sous-menu « Insérer après ce sonore » (https://github.com/dascritch/machincast/issues/1159).

Une seule suite, jouée sur les deux adaptateurs : la doublure et l'adaptateur PostgreSQL, sous le rôle de l'interface.
"""

from collections.abc import Callable, Iterator

import pytest

from machincast.interface.insertions_postgres import PostgresInsertions
from machincast.interface.insertions_repository import InsertionsRepository, Named
from machincast.plugins.repository import Unreachable
from tests.contrat.databases import as_interface, contract_database
from tests.doubles.insertions import InMemoryInsertions

SEQUENCES = [Named(1, "pub"), Named(2, "Annonces")]
BANKS = [Named(3, "Titres"), Named(4, "jingles")]

type Case = tuple[InsertionsRepository, Callable[[], None]]
"""L'adaptateur, aux séquences SEQUENCES et aux banques BANKS, et de quoi perdre la base."""


@pytest.fixture
def postgresql(request: pytest.FixtureRequest) -> Iterator[Case]:
	connect = contract_database(request)
	with connect() as owner, as_interface(connect) as reader:
		for sequence in SEQUENCES:
			owner.execute(
				"INSERT INTO sequences (id, internal_name) OVERRIDING SYSTEM VALUE VALUES (%s, %s)",
				(sequence.identifier, sequence.name),
			)
		for bank in BANKS:
			owner.execute(
				"INSERT INTO banks (id, internal_name, mode) OVERRIDING SYSTEM VALUE VALUES (%s, %s, 'random')",
				(bank.identifier, bank.name),
			)
		owner.execute(
			"INSERT INTO sequences (id, internal_name, deleted_at) OVERRIDING SYSTEM VALUE VALUES (9, 'Supprimée', now())"
		)
		owner.commit()
		yield PostgresInsertions(reader), reader.close


@pytest.fixture
def memory() -> Case:
	repository = InMemoryInsertions()
	repository.stored_sequences = list(SEQUENCES)
	repository.stored_banks = list(BANKS)

	def lose() -> None:
		repository.error = "connexion perdue"

	return repository, lose


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


def test_sequences_and_banks_come_by_name_whatever_its_case(case: Case) -> None:
	insertions, _lose = case
	assert insertions.sequences() == [Named(2, "Annonces"), Named(1, "pub")]
	assert insertions.banks() == [Named(4, "jingles"), Named(3, "Titres")]


@pytest.mark.parametrize("reading", ["sequences", "banks"])
def test_a_lost_database_is_unreachable(case: Case, reading: str) -> None:
	insertions, lose = case
	lose()
	with pytest.raises(Unreachable):
		getattr(insertions, reading)()
