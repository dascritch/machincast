"""Doublure en mémoire du port des sessions de l'intranet (machincast.webserver.sessions_repository), pour sa suite de
contrat et les scénarios de l'intranet sans PostgreSQL (https://github.com/dascritch/machincast/issues/1177).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta

from machincast.clock import Clock, SystemClock
from machincast.shared import passwords, totp
from machincast.webserver.sessions import (
	ATTEMPTS,
	DECOY,
	MAXIMUM_PENDING,
	Pending,
	Session,
	Validation,
	code,
	fingerprint,
	token,
)

DEFAULT_KEY = "clé de test des sessions"
"""La clé parameters.key des scénarios en mémoire."""


@dataclass
class Account:
	identifier: int
	name: str
	password_hash: str
	role: str = "consult"
	disabled: bool = False
	secret: str | None = None


@dataclass
class StoredSession:
	identifier: int
	user: int
	token_hash: str
	state: str = "pending"
	code: str | None = None
	attempts: int = 0
	accepted_at: datetime | None = None
	validate_before: datetime | None = None
	expires_at: datetime | None = None
	desk: bool = True
	totp: bool = False
	user_agent: str | None = None
	address: str | None = None
	validated_at: datetime | None = None
	ended_at: datetime | None = None
	origin: str = "intranet"


class InMemorySessions:
	def __init__(self, key: str = DEFAULT_KEY, clock: Clock | None = None) -> None:
		self.key = key
		self.clock: Clock = (clock) or (SystemClock())
		self.accounts: dict[int, Account] = {}
		self.sessions: list[StoredSession] = []
		self.browsers: dict[tuple[int, str], datetime] = {}
		self._next_account = 1
		self._next_session = 1

	def _now(self) -> datetime:
		return self.clock.now()

	def add_account(
		self, name: str, password: str, role: str = "consult", *, disabled: bool = False, secret: str | None = None
	) -> int:
		identifier = self._next_account
		self._next_account += 1
		self.accounts[identifier] = Account(identifier, name, passwords.digest(password), role, disabled, secret)
		return identifier

	def _account(self, identifier: int) -> Account | None:
		return self.accounts.get(identifier)

	def _session(self, value: str) -> StoredSession | None:
		hashed = fingerprint(value)
		found = None
		for stored in self.sessions:
			if stored.token_hash == hashed:
				found = stored
		return found

	def _state(self, stored: StoredSession, now: datetime) -> str:
		if (stored.state == "pending") and (stored.validate_before is not None) and (stored.validate_before < now):
			return "invalid"
		if (stored.state == "valid") and (stored.expires_at is not None) and (stored.expires_at < now):
			return "invalid"
		return stored.state

	def authenticate(self, name: str, password: str) -> int | None:
		found: Account | None = None
		for account in self.accounts.values():
			if (account.name == name) and (not account.disabled):
				found = account
		if found is None:
			passwords.matches(password, DECOY)
			return None
		if not passwords.matches(password, found.password_hash):
			return None
		return found.identifier

	def find(self, value: str) -> Session | None:
		stored = self._session(value)
		if stored is None:
			return None
		account = self._account(stored.user)
		if (account is None) or (account.disabled):
			return None
		now = self._now()
		return Session(stored.identifier, account.name, account.role, self._state(stored, now), stored.expires_at)

	def _expire(self, now: datetime) -> None:
		for stored in self.sessions:
			expired_pending = (
				(stored.state == "pending") and (stored.validate_before is not None) and (stored.validate_before < now)
			)
			expired_valid = (stored.state == "valid") and (stored.expires_at is not None) and (stored.expires_at < now)
			if (expired_pending) or (expired_valid):
				stored.state = "invalid"
				stored.code = None
				stored.ended_at = now

	def open_pending(
		self,
		user: int,
		value: str,
		validation: int,
		client: tuple[str, str],
		*,
		with_code: bool = True,
		steps: tuple[bool, bool] = (True, False),
	) -> str | None:
		now = self._now()
		self._expire(now)
		waiting = 0
		for stored in self.sessions:
			if (stored.user == user) and (stored.state == "pending"):
				waiting += 1
		if waiting >= MAXIMUM_PENDING:
			return None
		given = ""
		if (with_code) and (steps[0]):
			given = code()
		identifier = self._next_session
		self._next_session += 1
		self.sessions.append(
			StoredSession(
				identifier,
				user,
				fingerprint(value),
				state="pending",
				code=(given) or (None),
				validate_before=now + timedelta(minutes=validation),
				desk=steps[0],
				totp=steps[1],
				user_agent=client[0][:500],
				address=(client[1]) or (None),
			)
		)
		return given

	def open_valid(self, user: int, value: str, hours: int, client: tuple[str, str]) -> None:
		now = self._now()
		identifier = self._next_session
		self._next_session += 1
		self.sessions.append(
			StoredSession(
				identifier,
				user,
				fingerprint(value),
				state="valid",
				validate_before=None,
				expires_at=now + timedelta(hours=hours),
				validated_at=now,
				user_agent=client[0][:500],
				address=(client[1]) or (None),
			)
		)

	def has_authenticator(self, user: int) -> bool:
		account = self._account(user)
		return (account is not None) and (account.secret is not None)

	def known_browser(self, user: int, value: str | None) -> bool:
		if not value:
			return False
		key = (user, fingerprint(value))
		if key not in self.browsers:
			return False
		self.browsers[key] = self._now()
		return True

	def remember_browser(self, session: str) -> str:
		value = token()
		stored = self._session(session)
		if stored is None:
			return value
		self.browsers[(stored.user, fingerprint(value))] = self._now()
		return value

	def _pending(self, stored: StoredSession, now: datetime) -> Pending:
		return Pending(
			stored.identifier,
			stored.code,
			stored.attempts,
			stored.accepted_at is not None,
			(stored.validate_before is not None) and (stored.validate_before < now),
			stored.desk,
			stored.totp,
			stored.user,
		)

	def stage(self, value: str) -> str:
		stored = self._session(value)
		if (stored is None) or (stored.state != "pending"):
			return "invalid"
		pending = self._pending(stored, self._now())
		if pending.late:
			return "invalid"
		return pending.stage()

	def _wrong(self, stored: StoredSession, outcome: str) -> str:
		stored.attempts += 1
		if stored.attempts >= ATTEMPTS:
			stored.state = "invalid"
			stored.code = None
			stored.ended_at = self._now()
			return "exhausted"
		return outcome

	def _finish(self, stored: StoredSession, hours: int) -> str:
		now = self._now()
		stored.state = "valid"
		stored.code = None
		stored.validated_at = now
		stored.expires_at = now + timedelta(hours=hours)
		return "valid"

	def _totp_secret(self, stored: StoredSession, key: str | None) -> str:
		account = self._account(stored.user)
		if (account is None) or (account.secret is None) or (key != self.key):
			return ""
		return account.secret

	def _totp_code(self, stored: StoredSession, validation: Validation) -> str:
		assert validation.given is not None
		matched = None
		secret = self._totp_secret(stored, validation.key)
		if (secret != "") and (validation.at is not None):
			matched = totp.matching_step(secret, validation.given, validation.at)
		if (matched is None) or (matched <= validation.used.get(stored.user, -1)):
			return self._wrong(stored, "wrong_totp")
		validation.used[stored.user] = matched
		return self._finish(stored, validation.hours)

	def validate(self, validation: Validation) -> str:
		stored = self._session(validation.value)
		if (stored is None) or (stored.state != "pending"):
			return "invalid"
		now = self._now()
		pending = self._pending(stored, now)
		if pending.late:
			stored.state = "invalid"
			stored.code = None
			stored.ended_at = now
			return "invalid"
		if (pending.desk) and (not pending.accepted):
			return "waiting"
		chosen = pending.stage()
		if chosen == "ready":
			return self._finish(stored, validation.hours)
		if validation.given is None:
			return "waiting"
		if chosen == "code":
			expected = str(pending.code)
			given = validation.given.strip().replace(" ", "")
			if not secrets.compare_digest(expected, given):
				return self._wrong(stored, "wrong")
			if stored.totp:
				stored.code = None
				return "totp"
			return self._finish(stored, validation.hours)
		return self._totp_code(stored, validation)

	def end(self, value: str) -> None:
		stored = self._session(value)
		if (stored is not None) and (stored.state != "invalid"):
			stored.state = "invalid"
			stored.code = None
			stored.ended_at = self._now()

	def browser_logged_in(self) -> bool:
		return any(stored.origin == "intranet" for stored in self.sessions)

	def accept(self, value: str) -> None:
		"""Comme « Accepter » au pupitre : la session à valider peut recevoir son code."""
		stored = self._session(value)
		if (stored is not None) and (stored.state == "pending") and (stored.accepted_at is None):
			stored.accepted_at = self._now()

	def expire(self, value: str) -> None:
		"""Le délai d'une session est passé."""
		stored = self._session(value)
		if stored is None:
			return
		late = self._now() - timedelta(seconds=1)
		if stored.state == "pending":
			stored.validate_before = late
		if stored.state == "valid":
			stored.expires_at = late
