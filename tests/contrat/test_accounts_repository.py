"""Suite de contrat du port des comptes de l'intranet (https://github.com/dascritch/machincast/issues/1159).

Une seule suite, jouée sur les deux adaptateurs : la doublure et l'adaptateur PostgreSQL, sous le rôle de l'interface.
"""

from collections.abc import Callable, Iterator

import pytest

from machincast.interface.accounts_postgres import PostgresAccounts
from machincast.interface.accounts_repository import AccountsRepository
from machincast.plugins.repository import Unreachable
from tests.contrat.databases import as_interface, contract_database
from tests.doubles.accounts import InMemoryAccounts

HASH, OTHER_HASH = "scrypt$essai", "scrypt$autre"

type Case = tuple[AccountsRepository, Callable[[int], None], Callable[[], None]]
"""L'adaptateur, sans compte ; de quoi ouvrir deux sessions et connaître un navigateur à un compte ; et de quoi perdre
la base."""


@pytest.fixture
def postgresql(request: pytest.FixtureRequest) -> Iterator[Case]:
	connect = contract_database(request)
	with connect() as owner, as_interface(connect) as writer:
		owner.autocommit = True

		def connect_twice(account: int) -> None:
			owner.execute(
				"INSERT INTO api_sessions (user_id, token_hash, state, validate_before, expires_at) VALUES"
				" (%s, repeat('a', 64), 'valid', NULL, now() + interval '1 hour'),"
				" (%s, repeat('b', 64), 'pending', now() + interval '1 hour', NULL)",
				(account, account),
			)
			owner.execute("INSERT INTO api_browsers (user_id, token_hash) VALUES (%s, repeat('c', 64))", (account,))

		yield PostgresAccounts(writer), connect_twice, writer.close


@pytest.fixture
def memory() -> Case:
	repository = InMemoryAccounts()

	def connect_twice(account: int) -> None:
		repository.opened[account] = 2
		repository.users[account] = repository.users[account]._replace(browsers=1)

	def lose() -> None:
		repository.error = "connexion perdue"

	return repository, connect_twice, lose


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


def test_a_created_account_is_active_and_accounts_come_by_name(case: Case) -> None:
	accounts, _connect_twice, _lose = case
	second = accounts.create("zoe", HASH, "consult")
	first = accounts.create("alix", HASH, "actions")
	found = accounts.accounts()
	assert [(user.identifier, user.name, user.role) for user in found] == [
		(first, "alix", "actions"),
		(second, "zoe", "consult"),
	]
	assert [(user.disabled_at, user.authenticator, user.browsers) for user in found] == [(None, False, 0)] * 2


def test_a_name_is_taken_once_created(case: Case) -> None:
	accounts, _connect_twice, _lose = case
	assert not accounts.name_taken("alix")
	accounts.create("alix", HASH, "consult")
	assert accounts.name_taken("alix")


def test_the_role_changes(case: Case) -> None:
	accounts, _connect_twice, _lose = case
	account = accounts.create("alix", HASH, "consult")
	accounts.set_role(account, "actions")
	assert [user.role for user in accounts.accounts()] == ["actions"]


@pytest.mark.parametrize("disabling", [False, True], ids=["nouveau mot de passe", "compte désactivé"])
def test_sessions_end_and_browsers_are_forgotten(case: Case, disabling: bool) -> None:
	accounts, connect_twice, _lose = case
	account = accounts.create("alix", HASH, "consult")
	connect_twice(account)
	assert [user.browsers for user in accounts.accounts()] == [1]
	if disabling:
		assert (accounts.disable(account), accounts.disable(account)) == (2, 0)
	else:
		assert accounts.set_password(account, OTHER_HASH) == 2
	assert [(user.browsers, user.disabled_at is not None) for user in accounts.accounts()] == [(0, disabling)]


def test_an_enabled_account_connects_again(case: Case) -> None:
	accounts, _connect_twice, _lose = case
	account = accounts.create("alix", HASH, "consult")
	accounts.disable(account)
	accounts.enable(account)
	assert [user.disabled_at for user in accounts.accounts()] == [None]


def test_a_deleted_account_is_gone(case: Case) -> None:
	accounts, connect_twice, _lose = case
	account = accounts.create("alix", HASH, "consult")
	connect_twice(account)
	accounts.delete(account)
	assert accounts.accounts() == []


def test_a_lost_database_is_unreachable(case: Case) -> None:
	accounts, _connect_twice, lose = case
	account = accounts.create("alix", HASH, "consult")
	lose()
	for operation in (
		accounts.accounts,
		lambda: accounts.name_taken("alix"),
		lambda: accounts.create("zoe", HASH, "consult"),
		lambda: accounts.set_role(account, "actions"),
		lambda: accounts.set_password(account, OTHER_HASH),
		lambda: accounts.disable(account),
		lambda: accounts.enable(account),
		lambda: accounts.delete(account),
	):
		with pytest.raises(Unreachable):
			operation()
