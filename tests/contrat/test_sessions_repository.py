"""Suite de contrat du port des sessions de l'intranet et des navigateurs connus
(https://github.com/dascritch/machincast/issues/1177).

Une seule suite, jouée sur les deux adaptateurs : la doublure en mémoire et PostgresSessions, sous le rôle
machincast_webserver comme en production.
"""

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import pytest

from machincast.database import Role
from machincast.shared import passwords, totp
from machincast.shared.sealed import seal
from machincast.webserver.sessions import Validation, fingerprint
from machincast.webserver.sessions_postgres import PostgresSessions
from machincast.webserver.sessions_repository import SessionRepository
from tests.contrat.databases import contract_database
from tests.doubles.sessions import DEFAULT_KEY, InMemorySessions

SECRET = "JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"
AT = datetime(2026, 12, 28, 10, 0, 30, tzinfo=UTC)
CLIENT = ("Firefox/140", "10.0.0.31")


@dataclass
class Case:
	repository: SessionRepository
	add_account: Callable[..., int]
	accept: Callable[[str], None]
	expire: Callable[[str], None]


@pytest.fixture
def memory() -> Case:
	repository = InMemorySessions(key=DEFAULT_KEY)

	def add_account(
		name: str, password: str, role: str = "consult", *, disabled: bool = False, secret: str | None = None
	) -> int:
		return repository.add_account(name, password, role, disabled=disabled, secret=secret)

	return Case(repository, add_account, repository.accept, repository.expire)


@pytest.fixture
def postgresql(request: pytest.FixtureRequest) -> Iterator[Case]:
	connect = contract_database(request)

	def open_intranet() -> Any:
		connection = connect()
		connection.execute(f"SET ROLE {Role.INTRANET}")
		connection.commit()
		return connection

	with connect() as owner:
		owner.autocommit = True

		def add_account(
			name: str, password: str, role: str = "consult", *, disabled: bool = False, secret: str | None = None
		) -> int:
			line = owner.execute(
				"INSERT INTO api_users (name, password_hash, role, disabled_at)"
				" VALUES (%s, %s, %s, CASE WHEN %s THEN clock_timestamp() END) RETURNING id",
				(name, passwords.digest(password), role, disabled),
			).fetchone()
			assert line is not None
			identifier = int(line[0])
			if secret is not None:
				owner.execute(
					"UPDATE api_users SET totp_secret = %s WHERE id = %s",
					(seal(owner, secret, DEFAULT_KEY), identifier),
				)
			return identifier

		def accept(value: str) -> None:
			owner.execute(
				"UPDATE api_sessions SET accepted_at = clock_timestamp()"
				" WHERE token_hash = %s AND state = 'pending' AND accepted_at IS NULL",
				(fingerprint(value),),
			)

		def expire(value: str) -> None:
			owner.execute(
				"UPDATE api_sessions SET validate_before = clock_timestamp() - interval '1 second'"
				" WHERE token_hash = %s AND state = 'pending'",
				(fingerprint(value),),
			)
			owner.execute(
				"UPDATE api_sessions SET expires_at = clock_timestamp() - interval '1 second'"
				" WHERE token_hash = %s AND state = 'valid'",
				(fingerprint(value),),
			)

		yield Case(PostgresSessions(open_intranet), add_account, accept, expire)


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


def _wrong_code(given: str) -> str:
	return f"{(int(given) + 1) % 1_000_000:06d}"


def test_credentials_are_checked(case: Case) -> None:
	identifier = case.add_account("regie", "tisane-au-micro", "actions")
	case.add_account("stagiaire", "cafe-du-matin-1", disabled=True)
	assert case.repository.authenticate("regie", "tisane-au-micro") == identifier
	assert case.repository.authenticate("regie", "mauvais-mot") is None
	assert case.repository.authenticate("inconnu", "tisane-au-micro") is None
	assert case.repository.authenticate("stagiaire", "cafe-du-matin-1") is None


def test_a_pending_session_is_validated_by_its_code(case: Case) -> None:
	identifier = case.add_account("regie", "tisane-au-micro")
	given = case.repository.open_pending(identifier, "jeton-de-regie", 30, CLIENT)
	assert given is not None
	assert (len(given), given.isdigit()) == (6, True)
	found = case.repository.find("jeton-de-regie")
	assert found is not None
	assert (found.user, found.role, found.state) == ("regie", "consult", "pending")
	assert case.repository.stage("jeton-de-regie") == "code"
	case.accept("jeton-de-regie")
	assert case.repository.validate(Validation("jeton-de-regie", _wrong_code(given), 12)) == "wrong"
	assert case.repository.validate(Validation("jeton-de-regie", given, 12)) == "valid"
	valid = case.repository.find("jeton-de-regie")
	assert valid is not None
	assert (valid.state, valid.expires_at is not None) == ("valid", True)
	assert case.repository.browser_logged_in() is True


def test_an_unaccepted_connection_waits(case: Case) -> None:
	identifier = case.add_account("regie", "tisane-au-micro")
	given = case.repository.open_pending(identifier, "jeton-de-regie", 30, CLIENT)
	assert given is not None
	assert case.repository.validate(Validation("jeton-de-regie", given, 12)) == "waiting"
	case.accept("jeton-de-regie")
	assert case.repository.validate(Validation("jeton-de-regie", given, 12)) == "valid"


def test_a_pending_session_without_code_needs_only_acceptance(case: Case) -> None:
	identifier = case.add_account("regie", "tisane-au-micro")
	assert case.repository.open_pending(identifier, "jeton-de-regie", 30, CLIENT, with_code=False) == ""
	case.accept("jeton-de-regie")
	assert case.repository.validate(Validation("jeton-de-regie", None, 12)) == "valid"


def test_an_account_has_at_most_two_pending_sessions(case: Case) -> None:
	identifier = case.add_account("regie", "tisane-au-micro")
	assert case.repository.open_pending(identifier, "premier", 30, CLIENT) is not None
	assert case.repository.open_pending(identifier, "second", 30, CLIENT) is not None
	assert case.repository.open_pending(identifier, "troisieme", 30, CLIENT) is None


def test_five_wrong_codes_exhaust_the_session(case: Case) -> None:
	identifier = case.add_account("regie", "tisane-au-micro")
	given = case.repository.open_pending(identifier, "jeton-de-regie", 30, CLIENT)
	assert given is not None
	case.accept("jeton-de-regie")
	wrong = _wrong_code(given)
	for _attempt in range(4):
		assert case.repository.validate(Validation("jeton-de-regie", wrong, 12)) == "wrong"
	assert case.repository.validate(Validation("jeton-de-regie", wrong, 12)) == "exhausted"
	assert case.repository.stage("jeton-de-regie") == "invalid"
	found = case.repository.find("jeton-de-regie")
	assert found is not None
	assert found.state == "invalid"


def test_a_pending_session_past_its_delay_is_invalid(case: Case) -> None:
	identifier = case.add_account("regie", "tisane-au-micro")
	case.repository.open_pending(identifier, "jeton-de-regie", 30, CLIENT)
	case.expire("jeton-de-regie")
	assert case.repository.stage("jeton-de-regie") == "invalid"
	assert case.repository.validate(Validation("jeton-de-regie", None, 12)) == "invalid"


def test_a_valid_session_is_found_then_invalidated(case: Case) -> None:
	identifier = case.add_account("regie", "tisane-au-micro")
	case.repository.open_valid(identifier, "jeton-de-regie", 12, CLIENT)
	found = case.repository.find("jeton-de-regie")
	assert found is not None
	assert (found.state, case.repository.browser_logged_in()) == ("valid", True)
	case.repository.end("jeton-de-regie")
	ended = case.repository.find("jeton-de-regie")
	assert ended is not None
	assert ended.state == "invalid"


def test_a_valid_session_past_its_delay_is_invalid(case: Case) -> None:
	identifier = case.add_account("regie", "tisane-au-micro")
	case.repository.open_valid(identifier, "jeton-de-regie", 12, CLIENT)
	case.expire("jeton-de-regie")
	found = case.repository.find("jeton-de-regie")
	assert found is not None
	assert found.state == "invalid"


def test_a_known_browser_is_remembered_for_its_account(case: Case) -> None:
	identifier = case.add_account("regie", "tisane-au-micro")
	other = case.add_account("invite", "cafe-sans-sucre")
	case.repository.open_valid(identifier, "jeton-de-regie", 12, CLIENT)
	assert case.repository.known_browser(identifier, None) is False
	assert case.repository.known_browser(identifier, "inconnu") is False
	browser = case.repository.remember_browser("jeton-de-regie")
	assert case.repository.known_browser(identifier, browser) is True
	assert case.repository.known_browser(other, browser) is False


def test_the_authenticator_second_factor_is_checked(case: Case) -> None:
	identifier = case.add_account("regie", "tisane-au-micro", secret=SECRET)
	assert case.repository.has_authenticator(identifier) is True
	case.repository.open_pending(identifier, "jeton-de-regie", 30, CLIENT, with_code=False, steps=(False, True))
	assert case.repository.stage("jeton-de-regie") == "totp"
	used: dict[int, int] = {}
	assert case.repository.validate(Validation("jeton-de-regie", "000000", 12, AT, used, DEFAULT_KEY)) == "wrong_totp"
	good = totp.code(SECRET, AT)
	assert case.repository.validate(Validation("jeton-de-regie", good, 12, AT, used, DEFAULT_KEY)) == "valid"
	assert used[identifier] == totp.step(AT)
