"""Suite de contrat du port des connexions à distance (https://github.com/dascritch/machincast/issues/1159).

Une seule suite, jouée sur les deux adaptateurs : la doublure et PostgresRemoteConnections, sous le rôle de l'interface.
"""

import hashlib
from collections.abc import Callable, Iterator
from datetime import UTC, datetime, timedelta

import pytest

from machincast.interface.remote_connections_postgres import PostgresRemoteConnections
from machincast.interface.remote_connections_repository import Pending, RemoteConnectionsRepository
from machincast.plugins.repository import Unreachable
from tests.contrat.databases import Connection, as_interface, contract_database
from tests.doubles.remote_connections import InMemoryRemoteConnections

PASSWORD = "scrypt$fictive"
"""La base ne vérifie que la forme de l'empreinte."""
LATER = datetime.now(UTC).replace(microsecond=0) + timedelta(minutes=20)
DESK = Pending(12, "regie", "Firefox/140", "10.0.0.31", "042917", LATER, attempts=2)
NO_CODE = Pending(11, "studio", "", "", None, LATER)

type Case = tuple[RemoteConnectionsRepository, Callable[[Pending], None], Callable[[], None]]
"""L'adaptateur, de quoi demander une connexion, et de quoi perdre la base."""


def _ask(owner: Connection, pending: Pending) -> None:
	owner.execute(
		"WITH account AS (INSERT INTO api_users (name, password_hash, role) VALUES (%s, %s, 'consult') RETURNING id)"
		" INSERT INTO api_sessions (id, user_id, token_hash, code, user_agent, source_ip, validate_before, attempts)"
		" OVERRIDING SYSTEM VALUE SELECT %s, id, %s, %s, %s, %s, %s, %s FROM account",
		(
			pending.user,
			PASSWORD,
			pending.identifier,
			hashlib.sha256(str(pending.identifier).encode()).hexdigest(),
			pending.code,
			(pending.user_agent) or (None),
			(pending.address) or (None),
			pending.validate_before,
			pending.attempts,
		),
	)


@pytest.fixture
def postgresql(request: pytest.FixtureRequest) -> Iterator[Case]:
	connect = contract_database(request)
	with connect() as owner, as_interface(connect) as reader:
		owner.autocommit = True
		yield PostgresRemoteConnections(reader), lambda pending: _ask(owner, pending), reader.close


@pytest.fixture
def memory() -> Case:
	repository = InMemoryRemoteConnections()

	def lose() -> None:
		repository.error = "connexion perdue"

	return repository, repository.waiting.append, lose


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


def test_nobody_waits(case: Case) -> None:
	repository, _ask_for, _lose = case
	assert repository.pending() == []


def test_connections_wait_in_order(case: Case) -> None:
	repository, ask, _lose = case
	ask(DESK)
	ask(NO_CODE)
	assert repository.pending() == [DESK, NO_CODE]


def test_an_accepted_connection_still_waits(case: Case) -> None:
	repository, ask, _lose = case
	ask(DESK)
	ask(NO_CODE)
	repository.accept(DESK.identifier)
	assert repository.pending() == [DESK._replace(accepted=True), NO_CODE]


@pytest.mark.parametrize("accepted", [False, True])
def test_a_refused_connection_leaves(case: Case, accepted: bool) -> None:
	repository, ask, _lose = case
	ask(DESK)
	ask(NO_CODE)
	if accepted:
		repository.accept(DESK.identifier)
	repository.refuse(DESK.identifier)
	assert repository.pending() == [NO_CODE]


@pytest.mark.parametrize("asked", ["pending", "accept", "refuse"])
def test_a_lost_database_is_unreachable(case: Case, asked: str) -> None:
	repository, _ask_for, lose = case
	lose()
	arguments = {"pending": []}.get(asked, [DESK.identifier])
	with pytest.raises(Unreachable):
		getattr(repository, asked)(*arguments)
