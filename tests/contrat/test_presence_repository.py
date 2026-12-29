"""Suite de contrat du port de ce que la base a déjà (https://github.com/dascritch/machincast/issues/1159).

Une seule suite, jouée sur les deux adaptateurs : la doublure et l'adaptateur PostgreSQL, sous le rôle de l'interface.
"""

from collections.abc import Callable, Iterator
from dataclasses import dataclass

import pytest

from machincast.interface.presence_postgres import PostgresPresence
from machincast.interface.presence_repository import EventPresence, PresenceRepository
from machincast.plugins.repository import Unreachable
from tests.contrat.databases import as_interface, contract_database
from tests.doubles.presence import InMemoryPresence


@dataclass(frozen=True)
class Case:
	"""L'adaptateur, sur une base qui n'a qu'un événement supprimé, borné dans le temps."""

	presence: PresenceRepository
	add_event: Callable[[str | None, str | None], None]
	"""Un événement, avec son début et sa fin."""
	add_feed: Callable[[], None]
	add_account: Callable[[], None]
	lose: Callable[[], None]


@pytest.fixture
def postgresql(request: pytest.FixtureRequest) -> Iterator[Case]:
	connect = contract_database(request)
	with connect() as owner, as_interface(connect) as reader:
		owner.autocommit = True
		owner.execute(
			"INSERT INTO events (internal_name, priority, starts_at, ends_at, deleted_at)"
			" VALUES ('Supprimé', 'show', '2026-10-19 07:00', '2026-10-19 08:00', now())"
		)

		def add_event(start: str | None, end: str | None) -> None:
			owner.execute(
				"INSERT INTO events (internal_name, priority, starts_at, ends_at)"
				" SELECT 'Fil ' || count(*), 'background_programming', %s::timestamptz, %s::timestamptz FROM events",
				(start, end),
			)

		def add_feed() -> None:
			owner.execute("INSERT INTO feeds (name, url) VALUES ('Radio voisine', 'https://radio.exemple')")

		def add_account() -> None:
			owner.execute("INSERT INTO api_users (name, password_hash) VALUES ('marie', 'scrypt$essai')")

		yield Case(PostgresPresence(reader), add_event, add_feed, add_account, reader.close)


@pytest.fixture
def memory() -> Case:
	repository = InMemoryPresence()

	def add_event(start: str | None, end: str | None) -> None:
		repository.bounded.append((start, end) != (None, None))

	def add_feed() -> None:
		repository.feed_count += 1

	def add_account() -> None:
		repository.account_count += 1

	def lose() -> None:
		repository.error = "connexion perdue"

	return Case(repository, add_event, add_feed, add_account, lose)


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


def test_a_deleted_event_is_no_event(case: Case) -> None:
	assert case.presence.events() == EventPresence(exist=False, bounded=False)


@pytest.mark.parametrize("end", [None, "2026-10-19 08:00"])
def test_one_event_bounded_in_time_is_enough(case: Case, end: str | None) -> None:
	case.add_event(None, None)
	assert case.presence.events() == EventPresence(exist=True, bounded=False)
	case.add_event("2026-10-19 07:00", end)
	assert case.presence.events() == EventPresence(exist=True, bounded=True)


def test_feeds_and_accounts_are_there_or_not(case: Case) -> None:
	assert (case.presence.feeds(), case.presence.accounts()) == (False, False)
	case.add_feed()
	assert (case.presence.feeds(), case.presence.accounts()) == (True, False)
	case.add_account()
	assert (case.presence.feeds(), case.presence.accounts()) == (True, True)


def test_a_lost_database_is_unreachable(case: Case) -> None:
	case.lose()
	for operation in (case.presence.events, case.presence.feeds, case.presence.accounts):
		with pytest.raises(Unreachable):
			operation()
