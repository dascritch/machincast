"""Suite de contrat du port de l'application d'authentification d'un compte (https://github.com/dascritch/machincast/issues/1159).

Une seule suite, jouée sur les deux adaptateurs : la doublure et l'adaptateur PostgreSQL, sous le rôle de l'interface.
"""

from collections.abc import Callable, Iterator

import pytest

from machincast.interface.authenticators_postgres import PostgresAuthenticators
from machincast.interface.authenticators_repository import AuthenticatorsRepository
from machincast.plugins.repository import Unreachable
from machincast.shared.parameters import MissingSecretKey
from machincast.shared.result import Ok
from machincast.shared.sealed import unseal
from tests.contrat.databases import as_interface, contract_database
from tests.doubles.authenticators import InMemoryAuthenticators

ACCOUNT = 1
KEY = "une clé de test"
SECRET, OTHER_SECRET = "JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP", "KRSXG5CTMVRXEZLUKRSXG5CTMVRXEZLU"

type Case = tuple[AuthenticatorsRepository, AuthenticatorsRepository, Callable[[], str | None], Callable[[], None]]
"""L'adaptateur, au compte ACCOUNT à deux navigateurs connus ; le même sans clé ; la clé de l'application, déchiffrée ;
et de quoi perdre la base."""


@pytest.fixture
def postgresql(request: pytest.FixtureRequest) -> Iterator[Case]:
	connect = contract_database(request)
	with connect() as owner, as_interface(connect) as writer:
		owner.autocommit = True
		owner.execute(
			"INSERT INTO api_users (id, name, password_hash) OVERRIDING SYSTEM VALUE VALUES (%s, 'alix', 'scrypt$essai')",
			(ACCOUNT,),
		)
		owner.execute(
			"INSERT INTO api_browsers (user_id, token_hash) VALUES (%s, repeat('a', 64)), (%s, repeat('b', 64))",
			(ACCOUNT, ACCOUNT),
		)

		def secret() -> str | None:
			line = owner.execute("SELECT totp_secret FROM api_users WHERE id = %s", (ACCOUNT,)).fetchone()
			assert line is not None
			sealed = line[0]
			if sealed is None:
				return None
			assert sealed not in (SECRET, OTHER_SECRET), "la clé est en clair en base"
			found = unseal(owner, sealed, KEY, "essai")
			assert isinstance(found, Ok)
			return found.value

		yield PostgresAuthenticators(writer, KEY), PostgresAuthenticators(writer, None), secret, writer.close


@pytest.fixture
def memory() -> Case:
	repository = InMemoryAuthenticators()
	repository.browsers[ACCOUNT] = 2

	def lose() -> None:
		repository.error = "connexion perdue"

	return repository, InMemoryAuthenticators(key=False), lambda: repository.secrets.get(ACCOUNT), lose


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


def test_a_new_secret_replaces_the_former_one_until_it_is_removed(case: Case) -> None:
	authenticators, _without_key, secret, _lose = case
	authenticators.set_up(ACCOUNT, SECRET)
	authenticators.set_up(ACCOUNT, OTHER_SECRET)
	assert secret() == OTHER_SECRET
	authenticators.remove(ACCOUNT)
	assert secret() is None


def test_without_a_key_no_secret_is_kept(case: Case) -> None:
	authenticators, without_key, secret, _lose = case
	assert (authenticators.ready(), without_key.ready()) == (True, False)
	with pytest.raises(MissingSecretKey):
		without_key.set_up(ACCOUNT, SECRET)
	assert secret() is None


def test_browsers_are_forgotten_once(case: Case) -> None:
	authenticators, _without_key, _secret, _lose = case
	assert (authenticators.forget_browsers(ACCOUNT), authenticators.forget_browsers(ACCOUNT)) == (2, 0)


def test_a_lost_database_is_unreachable(case: Case) -> None:
	authenticators, _without_key, _secret, lose = case
	lose()
	with pytest.raises(Unreachable):
		authenticators.set_up(ACCOUNT, SECRET)
	with pytest.raises(Unreachable):
		authenticators.remove(ACCOUNT)
	with pytest.raises(Unreachable):
		authenticators.forget_browsers(ACCOUNT)
