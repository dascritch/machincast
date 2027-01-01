"""Suite de contrat du port de l'onglet Simulation (https://github.com/dascritch/machincast/issues/1159).

Une seule suite, jouée sur les deux adaptateurs : la doublure et PostgresSimulatedEvents, sous le rôle de l'interface. Les
genres, que ce port lit aussi, ont la leur (test_kinds_repository.py).
"""

from collections.abc import Callable, Iterator

import pytest
from psycopg import sql

from machincast.interface.simulated_events_postgres import PostgresSimulatedEvents
from machincast.interface.simulated_events_repository import SimulatedEventsRepository
from machincast.plugins.repository import Unreachable
from tests.contrat.databases import as_interface, contract_database
from tests.doubles.simulated_events import InMemorySimulatedEvents

type Create = Callable[[str, int], None]
type Case = tuple[SimulatedEventsRepository, Create, Create, Callable[[], None]]
"""L'adaptateur, de quoi créer un événement par son nom, un sonore par son emplacement, et de quoi perdre la base."""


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

		def store(location: str, identifier: int) -> None:
			kind, column = ("file", "location")
			if "://" in location:
				kind, column = ("stream", "stream_url")
			owner.execute(
				sql.SQL(
					"INSERT INTO sounds (id, type, {}, title, state) OVERRIDING SYSTEM VALUE"
					" VALUES (%s, %s, %s, 'Sonore', 'active')"
				).format(sql.Identifier(column)),
				(identifier, kind, location),
			)

		yield PostgresSimulatedEvents(reader), create, store, reader.close


@pytest.fixture
def memory() -> Case:
	repository = InMemorySimulatedEvents()

	def lose() -> None:
		repository.error = "connexion perdue"

	return repository, repository.events.__setitem__, repository.sounds.__setitem__, lose


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


def test_without_event_there_is_no_name(case: Case) -> None:
	repository, _create, _store, _lose = case
	assert repository.events_by_name() == {}


def test_each_event_is_found_by_its_name(case: Case) -> None:
	repository, create, _store, _lose = case
	create("Fil de jour", 4)
	create("Émission", 9)
	assert repository.events_by_name() == {"Fil de jour": 4, "Émission": 9}


def test_a_lost_database_is_unreachable(case: Case) -> None:
	repository, _create, _store, lose = case
	lose()
	with pytest.raises(Unreachable):
		repository.events_by_name()
	with pytest.raises(Unreachable):
		repository.sounds_by_location([])


def test_each_sound_is_found_by_its_location(case: Case) -> None:
	"""https://github.com/dascritch/machincast/issues/827"""
	repository, _create, store, _lose = case
	store("/srv/aube.flac", 4)
	store("https://flux.exemple/direct", 7)
	store("/srv/nuit.flac", 9)
	asked = ["/srv/aube.flac", "https://flux.exemple/direct", "/srv/inconnu.flac"]
	assert repository.sounds_by_location(asked) == {"/srv/aube.flac": 4, "https://flux.exemple/direct": 7}
	assert repository.sounds_by_location([]) == {}
