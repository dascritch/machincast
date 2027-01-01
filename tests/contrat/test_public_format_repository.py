"""Suite de contrat du port du format général du titrage public (https://github.com/dascritch/machincast/issues/170).

Une seule suite, jouée sur les deux adaptateurs : la doublure et PostgresPublicFormat, sous le rôle de l'interface.
"""

from collections.abc import Callable, Iterator

import pytest

from machincast.interface.public_format_postgres import PostgresPublicFormat
from machincast.interface.public_format_repository import PublicFormatRepository
from machincast.plugins.repository import Unreachable
from tests.contrat.databases import as_interface, contract_database
from tests.doubles.public_format import InMemoryPublicFormat

FORMAT = "♪ {artiste} - {titre} - Ma Radio"

type Case = tuple[PublicFormatRepository, Callable[[], None]]
"""L'adaptateur, et de quoi perdre la base."""


@pytest.fixture
def postgresql(request: pytest.FixtureRequest) -> Iterator[Case]:
	connect = contract_database(request)
	with as_interface(connect) as writer:
		yield PostgresPublicFormat(writer), writer.close


@pytest.fixture
def memory() -> Case:
	repository = InMemoryPublicFormat()

	def lose() -> None:
		repository.error = "connexion perdue"

	return repository, lose


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


def test_without_any_saving_there_is_no_format(case: Case) -> None:
	repository, _lose = case

	assert repository.sounds_format() == ""


def test_a_format_is_kept_as_it_was_typed_and_the_last_one_wins(case: Case) -> None:
	repository, _lose = case

	repository.keep_sounds_format("{titre}")
	repository.keep_sounds_format(FORMAT)

	assert repository.sounds_format() == FORMAT


def test_an_empty_format_removes_the_former_one(case: Case) -> None:
	repository, _lose = case
	repository.keep_sounds_format(FORMAT)

	repository.keep_sounds_format("")

	assert repository.sounds_format() == ""


def test_a_lost_database_is_told(case: Case) -> None:
	repository, lose = case
	lose()

	with pytest.raises(Unreachable):
		repository.sounds_format()
	with pytest.raises(Unreachable):
		repository.keep_sounds_format(FORMAT)
