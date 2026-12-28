"""Suite de contrat du port des genres d'éléments (https://github.com/dascritch/machincast/issues/1159).

Une seule suite, jouée sur les deux adaptateurs : la doublure et PostgresKinds, sous le rôle de l'interface.
"""

from collections.abc import Callable, Iterator

import pytest

from machincast.interface.kinds_postgres import PostgresKinds
from machincast.interface.kinds_repository import Counts, KindsRepository
from machincast.plugins.repository import Unreachable
from tests.contrat.databases import as_interface, contract_database
from tests.doubles.kinds import InMemoryKinds

type Case = tuple[KindsRepository, Callable[[Counts], None], Callable[[], None]]
"""L'adaptateur, de quoi créer tant d'éléments, plus un supprimé de chaque genre, et de quoi perdre la base."""


@pytest.fixture
def postgresql(request: pytest.FixtureRequest) -> Iterator[Case]:
	connect = contract_database(request)
	with connect() as owner, as_interface(connect) as reader:
		owner.autocommit = True

		def fill(counts: Counts) -> None:
			for table, column, value, count in (
				("events", "priority", "'background_programming'", counts.events),
				("sequences", "public_name", "NULL", counts.sequences),
				("banks", "mode", "'random'", counts.banks),
			):
				owner.execute(
					f"INSERT INTO {table} (internal_name, {column}, deleted_at)"
					f" SELECT 'n° ' || rank, {value}, CASE WHEN rank = 0 THEN now() END FROM generate_series(0, %s) rank",
					(count,),
				)

		yield PostgresKinds(reader), fill, reader.close


@pytest.fixture
def memory() -> Case:
	repository = InMemoryKinds()

	def fill(counts: Counts) -> None:
		repository.counted = counts

	def lose() -> None:
		repository.error = "connexion perdue"

	return repository, fill, lose


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


def test_an_empty_database_counts_nothing(case: Case) -> None:
	repository, _fill, _lose = case
	assert repository.counts() == Counts(0, 0, 0)


def test_each_kind_is_counted_without_the_deleted_ones(case: Case) -> None:
	repository, fill, _lose = case
	fill(Counts(3, 1, 2))
	assert repository.counts() == Counts(events=3, sequences=1, banks=2)


def test_a_lost_database_is_unreachable(case: Case) -> None:
	repository, _fill, lose = case
	lose()
	with pytest.raises(Unreachable):
		repository.counts()
