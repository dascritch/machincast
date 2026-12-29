"""Suite de contrat du port de l'onglet Simulation (https://github.com/dascritch/machincast/issues/1159).

Une seule suite, jouée sur les deux adaptateurs : la doublure et PostgresSimulatedEvents, sous le rôle de l'interface. Les
genres, que ce port lit aussi, ont la leur (test_kinds_repository.py).
"""

from collections.abc import Callable, Iterator

import pytest

from machincast.interface.simulated_events_postgres import PostgresSimulatedEvents
from machincast.interface.simulated_events_repository import SimulatedEventsRepository
from machincast.plugins.repository import Unreachable
from tests.contrat.databases import as_interface, contract_database
from tests.doubles.simulated_events import InMemorySimulatedEvents

type Case = tuple[SimulatedEventsRepository, Callable[[str, int], None], Callable[[], None]]
"""L'adaptateur, de quoi créer un événement, et de quoi perdre la base."""


@pytest.fixture
def postgresql(request: pytest.FixtureRequest) -> Iterator[Case]:
	connect = contract_database(request)
	with connect() as owner, as_interface(connect) as reader:
		owner.autocommit = True

		def create(name: str, identifier: int) -> None:
			owner.execute(
				"INSERT INTO events (id, internal_name, priority) OVERRIDING SYSTEM VALUE"
				" VALUES (%s, %s, 'background_programming')",
				(identifier, name),
			)

		yield PostgresSimulatedEvents(reader), create, reader.close


@pytest.fixture
def memory() -> Case:
	repository = InMemorySimulatedEvents()

	def lose() -> None:
		repository.error = "connexion perdue"

	return repository, repository.events.__setitem__, lose


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


def test_without_event_there_is_no_name(case: Case) -> None:
	repository, _create, _lose = case
	assert repository.events_by_name() == {}


def test_each_event_is_found_by_its_name(case: Case) -> None:
	repository, create, _lose = case
	create("Fil de jour", 4)
	create("Émission", 9)
	assert repository.events_by_name() == {"Fil de jour": 4, "Émission": 9}


def test_a_lost_database_is_unreachable(case: Case) -> None:
	repository, _create, lose = case
	lose()
	with pytest.raises(Unreachable):
		repository.events_by_name()
