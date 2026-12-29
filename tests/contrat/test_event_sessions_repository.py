"""Suite de contrat du port des sessions d'un événement (https://github.com/dascritch/machincast/issues/1159).

Une seule suite, jouée sur les deux adaptateurs : la doublure et l'adaptateur PostgreSQL, sous le rôle de l'interface.
"""

from collections.abc import Callable, Iterator
from datetime import date, datetime, timedelta

import pytest

from machincast.interface.event_sessions_postgres import PostgresEventSessions
from machincast.interface.event_sessions_repository import EventSessionsRepository
from machincast.interface.sessions import Session
from machincast.plugins.repository import Unreachable
from machincast.shared.grid import NEVER, Event, Priority, wall_hour
from machincast.shared.grid_postgres import PostgresGrid
from tests.contrat.databases import as_interface, contract_database
from tests.doubles.event_sessions import InMemoryEventSessions
from tests.doubles.grid import InMemoryGrid

HOUR = timedelta(hours=1)
MONDAY = datetime(2026, 10, 19, 7)
SHOW_ID, DELETED_ID = 900_001, 900_002
"""Loin des identifiants que la base donne aux copies."""
SHOW = Event(
	SHOW_ID, "Matinale", Priority.SHOW, MONDAY.astimezone(), (MONDAY + HOUR).astimezone(), frozenset({0}), NEVER
)
SESSION = Session(SHOW, MONDAY, MONDAY + HOUR)
NEXT_WEEK = Session(SHOW, MONDAY + timedelta(weeks=1), MONDAY + timedelta(weeks=1) + HOUR)
WEDNESDAY = datetime(2026, 10, 21, 10)

type Case = tuple[EventSessionsRepository, Callable[[int], Event | None], Callable[[], None]]
"""L'adaptateur, à l'émission SHOW du lundi ; un événement, relu ; et de quoi perdre la base."""


@pytest.fixture
def postgresql(request: pytest.FixtureRequest) -> Iterator[Case]:
	connect = contract_database(request)
	with connect() as owner, connect() as reader, as_interface(connect) as writer:
		owner.execute(
			"INSERT INTO events (id, internal_name, priority, starts_at, ends_at, recurrence_days)"
			" OVERRIDING SYSTEM VALUE VALUES (%s, %s, 'show', %s, %s, '{monday}')",
			(SHOW.id, SHOW.name, SHOW.start, SHOW.end),
		)
		owner.execute(
			"INSERT INTO events (id, internal_name, priority, deleted_at) OVERRIDING SYSTEM VALUE"
			" VALUES (%s, 'Supprimée', 'background_programming', now())",
			(DELETED_ID,),
		)
		owner.commit()
		yield PostgresEventSessions(writer), PostgresGrid(reader, None).event, writer.close


@pytest.fixture
def memory() -> Case:
	deleted = Event(DELETED_ID, "Supprimée", Priority.SHOW, None, None, frozenset(), NEVER, deleted_at=NEVER)
	grid = InMemoryGrid([SHOW, deleted])
	repository = InMemoryEventSessions(grid)

	def lose() -> None:
		repository.error = "connexion perdue"

	return repository, grid.event, lose


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


def _skipped(case: Case) -> frozenset[date]:
	_sessions, event, _lose = case
	found = event(SHOW.id)
	assert found is not None
	return found.skipped_list


def test_a_session_is_skipped_once_then_reinstated(case: Case) -> None:
	sessions, _event, _lose = case
	sessions.skip(SESSION)
	sessions.skip(SESSION)
	sessions.skip(NEXT_WEEK)
	assert _skipped(case) == {MONDAY.date(), NEXT_WEEK.start.date()}
	sessions.reinstate(SESSION)
	assert _skipped(case) == {NEXT_WEEK.start.date()}


@pytest.mark.parametrize("end", [WEDNESDAY + HOUR, None], ids=["avec une fin", "sans fin"])
def test_a_scheduled_session_is_a_single_copy_of_its_event(case: Case, end: datetime | None) -> None:
	sessions, event, _lose = case
	sessions.skip(SESSION)
	copy = event(sessions.schedule(Session(SHOW, WEDNESDAY, end), "Matinale du mercredi"))
	assert copy is not None
	assert (copy.name, copy.priority, copy.days, copy.skipped_list) == (
		"Matinale du mercredi",
		Priority.SHOW,
		frozenset(),
		frozenset(),
	)
	assert copy.start is not None
	assert wall_hour(copy.start) == WEDNESDAY
	assert (copy.end is None) == (end is None)
	if copy.end is not None:
		assert wall_hour(copy.end) == end


def test_a_name_is_taken_by_an_event_that_is_not_deleted(case: Case) -> None:
	sessions, _event, _lose = case
	assert [sessions.name_taken(name) for name in ("Matinale", "Supprimée", "Autre")] == [True, False, False]


def test_together_an_error_undoes_everything(case: Case) -> None:
	sessions, event, _lose = case
	copies = []
	with pytest.raises(ZeroDivisionError), sessions.together():
		sessions.skip(SESSION)
		copies.append(sessions.schedule(Session(SHOW, WEDNESDAY, None), "Copie"))
		raise ZeroDivisionError
	assert (_skipped(case), event(copies[0])) == (frozenset(), None)


def test_a_lost_database_is_unreachable(case: Case) -> None:
	sessions, _event, lose = case
	lose()
	for operation in (
		lambda: sessions.skip(SESSION),
		lambda: sessions.reinstate(SESSION),
		lambda: sessions.schedule(SESSION, "Copie"),
		lambda: sessions.name_taken("Copie"),
	):
		with pytest.raises(Unreachable):
			operation()
	with pytest.raises(Unreachable), sessions.together():
		pass
