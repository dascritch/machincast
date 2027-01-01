"""Suite de contrat du port du calendrier (https://github.com/dascritch/machincast/issues/1159).

Une seule suite, jouée sur les deux adaptateurs : la doublure et l'adaptateur PostgreSQL, sous le rôle de l'interface.
"""

import uuid
from collections.abc import Callable, Iterator
from datetime import datetime, timedelta

import pytest

from machincast.interface.calendar_postgres import PostgresCalendar
from machincast.interface.calendar_repository import CalendarRepository, Play
from machincast.plugins.repository import Unreachable
from machincast.shared.grid import NEVER, Event, Priority
from machincast.shared.grid_postgres import PostgresGrid
from tests.contrat.databases import as_interface, contract_database
from tests.doubles.calendar import InMemoryCalendar
from tests.doubles.grid import InMemoryGrid

MORNING = datetime(2026, 10, 19, 7)
"""Un lundi, en heure murale."""
HOUR = timedelta(hours=1)
SHOW, DELETED = 4, 9
PUBLIC_NAMES = {SHOW: "Le réveil", DELETED: "♪ {titre}"}
"""Un format ne nomme pas une émission (https://github.com/dascritch/machincast/issues/170)."""


def _event(identifier: int, name: str, deleted_at: datetime | None) -> Event:
	start = MORNING.astimezone()
	return Event(identifier, name, Priority.SHOW, start, start + HOUR, frozenset({0}), NEVER, deleted_at=deleted_at)


EVENTS = [_event(SHOW, "Matinale", None), _event(DELETED, "Ancienne", (MORNING + 9 * HOUR).astimezone())]
FIRST = Play(MORNING, MORNING + HOUR, SHOW, "Matinale", Priority.SHOW)
NAMELESS = Play(MORNING + HOUR, MORNING + 2 * HOUR, None, None, None)
ONGOING = Play(MORNING + 2 * HOUR, None, DELETED, "Ancienne", Priority.SHOW)
PLAYS = [FIRST, NAMELESS, ONGOING]

type Case = tuple[CalendarRepository, Callable[[], None]]
"""L'adaptateur, aux événements EVENTS et aux passages PLAYS, et de quoi perdre la base."""


@pytest.fixture
def postgresql(request: pytest.FixtureRequest) -> Iterator[Case]:
	connect = contract_database(request)
	with connect() as owner, as_interface(connect) as reader:
		for event in EVENTS:
			owner.execute(
				"INSERT INTO events (id, internal_name, public_name, priority, starts_at, ends_at, recurrence_days, deleted_at)"
				" OVERRIDING SYSTEM VALUE VALUES (%s, %s, %s, 'show', %s, %s, '{monday}', %s)",
				(event.id, event.name, PUBLIC_NAMES[event.id], event.start, event.end, event.deleted_at),
			)
		for play in PLAYS:
			owner.execute(
				"INSERT INTO airplay (play_id, started_at, event_id) VALUES (%s, %s, %s)",
				(uuid.uuid4(), play.start.astimezone(), play.id_event),
			)
		owner.execute(
			"UPDATE airplay SET ended_at = started_at + interval '1 hour', played_duration = '1 hour', without_incident = true"
			" WHERE started_at < %s",
			(ONGOING.start.astimezone(),),
		)
		owner.commit()
		yield PostgresCalendar(reader, PostgresGrid(reader, None)), reader.close


@pytest.fixture
def memory() -> Case:
	repository = InMemoryCalendar(InMemoryGrid(EVENTS))
	repository.public_names = dict(PUBLIC_NAMES)
	repository.plays = list(reversed(PLAYS))

	def lose() -> None:
		repository.error = "connexion perdue"

	return repository, lose


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


def test_a_period_has_the_whole_grid_deleted_events_too_and_the_public_names(case: Case) -> None:
	calendar, _lose = case
	stored = calendar.period(MORNING, MORNING + HOUR)
	assert [event.name for event in stored.events] == ["Matinale", "Ancienne"]
	assert stored.public_names == {SHOW: "Le réveil", DELETED: None}


def test_a_period_has_the_plays_started_in_it_in_wall_time(case: Case) -> None:
	calendar, _lose = case
	assert calendar.period(MORNING, MORNING + 3 * HOUR).plays == PLAYS
	assert calendar.period(MORNING + HOUR, MORNING + 2 * HOUR).plays == [NAMELESS]


def test_the_typical_week_has_no_deleted_event(case: Case) -> None:
	calendar, _lose = case
	stored = calendar.typical_week()
	assert [event.name for event in stored.events] == ["Matinale"]
	assert (stored.slots, stored.public_names[SHOW]) == ({}, "Le réveil")


def test_a_lost_database_is_unreachable(case: Case) -> None:
	calendar, lose = case
	lose()
	with pytest.raises(Unreachable):
		calendar.period(MORNING, MORNING + HOUR)
	with pytest.raises(Unreachable):
		calendar.typical_week()
