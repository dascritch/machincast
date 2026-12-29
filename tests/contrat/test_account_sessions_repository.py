"""Suite de contrat du port des sessions d'un compte de l'intranet (https://github.com/dascritch/machincast/issues/1159).

Une seule suite, jouée sur les deux adaptateurs : la doublure et l'adaptateur PostgreSQL, sous le rôle de l'interface.
"""

from collections.abc import Callable, Iterator
from datetime import timedelta

import pytest

from machincast.interface.account_sessions_postgres import PostgresAccountSessions
from machincast.interface.account_sessions_repository import AccountSessionsRepository
from machincast.plugins.repository import Unreachable
from tests.contrat.databases import as_interface, contract_database
from tests.doubles.account_sessions import InMemoryAccountSessions

ACCOUNT, OTHER = 1, 2
HASH, OTHER_HASH = "a" * 64, "b" * 64

type Case = tuple[AccountSessionsRepository, Callable[[], None]]
"""L'adaptateur, aux comptes ACCOUNT et OTHER sans session, et de quoi perdre la base."""


@pytest.fixture
def postgresql(request: pytest.FixtureRequest) -> Iterator[Case]:
	connect = contract_database(request)
	with connect() as owner, as_interface(connect) as writer:
		for account in (ACCOUNT, OTHER):
			owner.execute(
				"INSERT INTO api_users (id, name, password_hash) OVERRIDING SYSTEM VALUE VALUES (%s, %s, 'scrypt$essai')",
				(account, f"compte{account}"),
			)
		owner.commit()
		yield PostgresAccountSessions(writer), writer.close


@pytest.fixture
def memory() -> Case:
	repository = InMemoryAccountSessions()

	def lose() -> None:
		repository.error = "connexion perdue"

	return repository, lose


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


def test_a_created_session_is_valid_at_once_for_its_hours(case: Case) -> None:
	sessions, _lose = case
	sessions.create(ACCOUNT, HASH, 12)
	(opened,) = sessions.sessions(ACCOUNT)
	assert (opened.state, opened.origin, opened.address, opened.user_agent) == ("valid", "interface", "", "")
	assert opened.limit is not None
	assert abs(opened.limit - opened.created_at - timedelta(hours=12)) < timedelta(seconds=5)
	assert sessions.sessions(OTHER) == []


def test_the_latest_session_comes_first_and_only_the_named_one_ends(case: Case) -> None:
	sessions, _lose = case
	sessions.create(ACCOUNT, HASH, 1)
	(first,) = sessions.sessions(ACCOUNT)
	sessions.create(ACCOUNT, OTHER_HASH, 1)
	sessions.invalidate(first.identifier)
	latest, oldest = sessions.sessions(ACCOUNT)
	assert (latest.state, oldest.identifier, oldest.state) == ("valid", first.identifier, "invalid")


def test_a_lost_database_is_unreachable(case: Case) -> None:
	sessions, lose = case
	lose()
	with pytest.raises(Unreachable):
		sessions.sessions(ACCOUNT)
	with pytest.raises(Unreachable):
		sessions.create(ACCOUNT, HASH, 1)
	with pytest.raises(Unreachable):
		sessions.invalidate(1)


def test_a_session_past_its_delay_is_invalid(request: pytest.FixtureRequest) -> None:
	"""De PostgreSQL seul : la doublure n'a pas d'heure qui passe."""
	connect = contract_database(request)
	with connect() as owner, as_interface(connect) as writer:
		owner.execute(
			"INSERT INTO api_users (id, name, password_hash) OVERRIDING SYSTEM VALUE VALUES (%s, 'alix', 'scrypt$essai')",
			(ACCOUNT,),
		)
		owner.execute(
			"INSERT INTO api_sessions (user_id, token_hash, state, expires_at) VALUES (%s, %s, 'valid', now() - interval '1 s')",
			(ACCOUNT, HASH),
		)
		owner.commit()
		assert [opened.state for opened in PostgresAccountSessions(writer).sessions(ACCOUNT)] == ["invalid"]
