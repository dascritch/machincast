"""Suite de contrat du port de la fenêtre « Vérifier la grille » (https://github.com/dascritch/machincast/issues/1159).

Une seule suite, jouée sur les deux adaptateurs : la doublure et l'adaptateur PostgreSQL, sous le rôle de l'interface.
"""

from collections.abc import Callable, Iterator
from datetime import date

import pytest

from machincast.interface.grid_check_postgres import PostgresGridCheck
from machincast.interface.grid_check_repository import CancelledSession, GridCheckRepository
from machincast.plugins.repository import Unreachable
from tests.contrat.databases import as_interface, contract_database
from tests.doubles.grid_check import InMemoryGridCheck

MONDAY = date(2026, 10, 19)
TUESDAY = date(2026, 10, 20)
SHOW, OTHER = 4, 9
SESSIONS = [CancelledSession(OTHER, TUESDAY), CancelledSession(SHOW, MONDAY), CancelledSession(SHOW, TUESDAY)]

type Case = tuple[GridCheckRepository, Callable[[], None]]
"""L'adaptateur, aux sessions annulées SESSIONS, et de quoi perdre la base."""


@pytest.fixture
def postgresql(request: pytest.FixtureRequest) -> Iterator[Case]:
	connect = contract_database(request)
	with connect() as owner, as_interface(connect) as writer:
		for identifier in (SHOW, OTHER):
			owner.execute(
				"INSERT INTO events (id, internal_name, priority) OVERRIDING SYSTEM VALUE VALUES (%s, %s, 'background_programming')",
				(identifier, f"Émission {identifier}"),
			)
		for session in SESSIONS:
			owner.execute("INSERT INTO event_skips (event_id, day) VALUES (%s, %s)", (session.event, session.day))
		owner.commit()
		yield PostgresGridCheck(writer), writer.close


@pytest.fixture
def memory() -> Case:
	repository = InMemoryGridCheck()
	repository.cancelled = list(SESSIONS)

	def lose() -> None:
		repository.error = "connexion perdue"

	return repository, lose


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


def test_cancelled_sessions_come_by_day_then_by_event_from_a_day_on(case: Case) -> None:
	checks, _lose = case
	assert checks.cancelled_sessions(MONDAY) == [
		CancelledSession(SHOW, MONDAY),
		CancelledSession(SHOW, TUESDAY),
		CancelledSession(OTHER, TUESDAY),
	]
	assert checks.cancelled_sessions(TUESDAY) == [CancelledSession(SHOW, TUESDAY), CancelledSession(OTHER, TUESDAY)]


def test_a_reinstated_session_is_no_longer_cancelled(case: Case) -> None:
	checks, _lose = case
	checks.reinstate(CancelledSession(SHOW, TUESDAY))
	checks.reinstate(CancelledSession(SHOW, TUESDAY))
	assert checks.cancelled_sessions(TUESDAY) == [CancelledSession(OTHER, TUESDAY)]


def test_together_everything_is_reinstated(case: Case) -> None:
	checks, _lose = case
	with checks.together():
		for session in checks.cancelled_sessions(MONDAY):
			checks.reinstate(session)
	assert checks.cancelled_sessions(MONDAY) == []


def test_together_an_error_undoes_everything(case: Case) -> None:
	checks, _lose = case
	before = checks.cancelled_sessions(MONDAY)
	with pytest.raises(ZeroDivisionError), checks.together():
		checks.reinstate(CancelledSession(SHOW, MONDAY))
		raise ZeroDivisionError
	assert checks.cancelled_sessions(MONDAY) == before


def test_a_lost_database_is_unreachable(case: Case) -> None:
	checks, lose = case
	lose()
	with pytest.raises(Unreachable):
		checks.cancelled_sessions(MONDAY)
	with pytest.raises(Unreachable):
		checks.reinstate(CancelledSession(SHOW, MONDAY))
	with pytest.raises(Unreachable), checks.together():
		pass
