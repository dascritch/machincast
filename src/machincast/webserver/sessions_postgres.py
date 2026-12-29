"""L'adaptateur PostgreSQL des sessions de l'intranet et des navigateurs connus
(https://github.com/dascritch/machincast/issues/1177).

Chaque opération ouvre sa connexion au rôle machincast_webserver, par la fonction reçue à la construction, et la
referme. Elle reprend les règles de machincast.webserver.sessions, dans la transaction de son opération ; les
requêtes sont dans machincast.webserver.queries.
"""

import logging
import secrets
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

import psycopg
from psycopg.rows import TupleRow

from machincast.shared import passwords, totp
from machincast.shared.result import Err, Ok
from machincast.shared.sealed import unseal
from machincast.webserver import queries
from machincast.webserver.sessions import (
	ACCOUNTS,
	ATTEMPTS,
	DECOY,
	MAXIMUM_PENDING,
	PENDING_LOCK,
	Pending,
	Session,
	Validation,
	code,
	fingerprint,
	token,
)

log = logging.getLogger(__name__)

Connection = psycopg.Connection[TupleRow]
Connect = Callable[[], Connection]


def _pending(connection: Connection, value: str, *, lock: bool) -> Pending | None:
	row = queries.pending_session(connection, fingerprint(value), lock=lock)
	if row is None:
		return None
	identifier, expected, attempts, accepted_at, late, desk, totp_needed, user = row
	assert isinstance(identifier, int)
	assert isinstance(attempts, int)
	assert isinstance(user, int)
	found_code = None
	if expected is not None:
		found_code = str(expected)
	return Pending(
		identifier,
		found_code,
		attempts,
		accepted_at is not None,
		bool(late),
		bool(desk),
		bool(totp_needed),
		user,
	)


def _totp_key(connection: Connection, user: int, key: str | None) -> str:
	"""La clé de l'application d'authentification du compte, déchiffrée pour vérifier un code, et là seulement
	(https://github.com/dascritch/machincast/issues/1156) ; vide si parameters.key manque ou ne la déchiffre pas :
	aucun code n'est alors le bon, et le journal le dit."""
	match unseal(connection, queries.sealed_totp_key(connection, user), (key) or (""), ACCOUNTS):
		case Ok(value=found):
			return found
		case Err(error=error):
			log.error(str(error))
			return ""


def _wrong(connection: Connection, found: Pending, outcome: str) -> str:
	if found.attempts + 1 >= ATTEMPTS:
		queries.exhaust(connection, found.identifier)
		return "exhausted"
	queries.wrong_attempt(connection, found.identifier)
	return outcome


def _desk_code(connection: Connection, found: Pending, validation: Validation) -> str:
	assert validation.given is not None
	if not secrets.compare_digest(str(found.code), validation.given.strip().replace(" ", "")):
		return _wrong(connection, found, "wrong")
	if found.totp:
		queries.clear_code(connection, found.identifier)
		return "totp"
	queries.validate(connection, found.identifier, validation.hours)
	return "valid"


def _totp_code(connection: Connection, found: Pending, validation: Validation) -> str:
	assert validation.given is not None
	matched = None
	secret = _totp_key(connection, found.user, validation.key)
	if (secret != "") and (validation.at is not None):
		matched = totp.matching_step(secret, validation.given, validation.at)
	# Un code déjà accepté pour ce compte ne sert pas deux fois.
	if (matched is None) or (matched <= validation.used.get(found.user, -1)):
		return _wrong(connection, found, "wrong_totp")
	validation.used[found.user] = matched
	queries.validate(connection, found.identifier, validation.hours)
	return "valid"


@dataclass(frozen=True)
class PostgresSessions:
	"""Les sessions et les navigateurs connus, lus et écrits dans la base, une connexion par opération."""

	connect: Connect

	def authenticate(self, name: str, password: str) -> int | None:
		with self.connect() as connection, connection.transaction():
			row = queries.password_of(connection, name)
		if row is None:
			passwords.matches(password, DECOY)
			return None
		identifier, stored = row
		if not passwords.matches(password, str(stored)):
			return None
		assert isinstance(identifier, int)
		return identifier

	def find(self, value: str) -> Session | None:
		"""La session de ce jeton, d'un compte actif ; None, jeton inconnu ou compte désactivé."""
		with self.connect() as connection, connection.transaction():
			# Le délai se juge à la lecture, sans rien écrire : chaque requête lit, seule la connexion ou la
			# validation écrit (https://github.com/dascritch/machincast/issues/553).
			row = queries.session_of(connection, fingerprint(value))
		if row is None:
			return None
		identifier, user, role, state, expires_at = row
		assert isinstance(identifier, int)
		assert (expires_at is None) or (isinstance(expires_at, datetime))
		return Session(identifier, str(user), str(role), str(state), expires_at)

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
		"""Une session à valider dans les minutes de validation ; None si le compte a déjà MAXIMUM_PENDING sessions à
		valider."""
		user_agent, address = client
		given = ""
		if (with_code) and (steps[0]):
			given = code()
		with self.connect() as connection, connection.transaction():
			queries.expire_sessions(connection)
			# Le compte verrouillé le temps de compter, sans droit d'écriture sur api_users : deux connexions
			# simultanées ne dépassent pas la limite.
			queries.lock_user(connection, PENDING_LOCK, user)
			if queries.pending_count(connection, user) >= MAXIMUM_PENDING:
				return None
			queries.insert_pending(
				connection,
				user,
				fingerprint(value),
				(given) or (None),
				(user_agent[:500], (address) or (None)),
				validation,
				steps,
			)
		return given

	def open_valid(self, user: int, value: str, hours: int, client: tuple[str, str]) -> None:
		"""Une session valide aussitôt, pour hours heures, sans validation au pupitre
		(https://github.com/dascritch/machincast/issues/600)."""
		user_agent, address = client
		with self.connect() as connection, connection.transaction():
			queries.insert_valid(connection, user, fingerprint(value), (user_agent[:500], (address) or (None)), hours)

	def has_authenticator(self, user: int) -> bool:
		"""Le compte a une application d'authentification."""
		with self.connect() as connection, connection.transaction():
			return queries.has_authenticator(connection, user)

	def known_browser(self, user: int, value: str | None) -> bool:
		"""Le cookie de ce navigateur est celui d'un navigateur connu du compte
		(https://github.com/dascritch/machincast/issues/601)."""
		if not value:
			return False
		with self.connect() as connection, connection.transaction():
			return queries.known_browser(connection, user, fingerprint(value))

	def remember_browser(self, session: str) -> str:
		"""Le navigateur de cette session, désormais valide, retenu pour son compte : le cookie à lui donner, dont la
		base ne garde que l'empreinte (https://github.com/dascritch/machincast/issues/601)."""
		value = token()
		with self.connect() as connection, connection.transaction():
			queries.remember_browser(connection, fingerprint(value), fingerprint(session))
		return value

	def stage(self, value: str) -> str:
		"""Ce qu'attend la session à valider de ce jeton (Pending.stage), sans rien écrire ; « invalid », elle ne se
		valide plus."""
		with self.connect() as connection, connection.transaction():
			found = _pending(connection, value, lock=False)
		if (found is None) or (found.late):
			return "invalid"
		return found.stage()

	def validate(self, validation: Validation) -> str:
		"""Le code saisi : « waiting », la connexion pas encore acceptée au pupitre, sans essayer le code ; « valid »,
		la session validée pour hours heures ; « totp », le code du pupitre exact, reste celui de l'application
		d'authentification (https://github.com/dascritch/machincast/issues/601) ; « wrong » et « wrong_totp », un code
		faux, encore permis ; « exhausted », un code faux, le dernier permis, qui rend la session invalide ; « invalid »,
		la session ne se valide plus."""
		with self.connect() as connection, connection.transaction():
			found = _pending(connection, validation.value, lock=True)
			if found is None:
				return "invalid"
			if found.late:
				queries.invalidate(connection, found.identifier)
				return "invalid"
			if (found.desk) and (not found.accepted):
				# Pas encore acceptée au pupitre : le code n'y est pas encore donné, aucun n'est essayé.
				return "waiting"
			chosen = found.stage()
			if chosen == "ready":
				queries.validate(connection, found.identifier, validation.hours)
				return "valid"
			if validation.given is None:
				# Rien de saisi : la page relue, qui ne fait entrer qu'une session qui n'attend plus rien.
				return "waiting"
			if chosen == "code":
				return _desk_code(connection, found, validation)
			return _totp_code(connection, found, validation)

	def end(self, value: str) -> None:
		"""La déconnexion : la session devient invalide."""
		with self.connect() as connection, connection.transaction():
			queries.end(connection, fingerprint(value))

	def browser_logged_in(self) -> bool:
		"""Une connexion par le navigateur, à l'intranet, a déjà eu lieu."""
		with self.connect() as connection, connection.transaction():
			return queries.browser_logged_in(connection)
