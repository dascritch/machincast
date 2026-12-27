"""Requêtes de l'onglet « API » : les comptes de l'intranet et de l'API
(https://github.com/dascritch/machincast/issues/537).

Le mot de passe n'arrive ici que par son empreinte (machincast.shared.passwords).
"""

from datetime import datetime
from typing import NamedTuple

import psycopg
from psycopg.rows import TupleRow

from machincast.shared.sealed import seal

Connection = psycopg.Connection[TupleRow]
ROLES = ("consult", "actions")
"""Les rôles d'un compte, dans l'ordre du type api_role."""


class User(NamedTuple):
	"""Un compte, tel que le montre l'onglet."""

	identifier: int
	name: str
	role: str
	disabled_at: datetime | None
	created_at: datetime
	authenticator: bool = False
	"""Son application d'authentification est réglée (https://github.com/dascritch/machincast/issues/601)."""
	browsers: int = 0
	"""Ses navigateurs connus (https://github.com/dascritch/machincast/issues/601)."""


def exist(connection: Connection) -> bool:
	"""Un compte au moins est en base (https://github.com/dascritch/machincast/issues/374) ; dans une transaction."""
	line = connection.execute("SELECT EXISTS (SELECT 1 FROM api_users)").fetchone()
	assert line is not None
	return bool(line[0])


def users(connection: Connection) -> list[User]:
	"""Les comptes, par nom."""
	found = []
	for row in connection.execute(
		"SELECT u.id, u.name, u.role::text, u.disabled_at, u.created_at, u.totp_secret IS NOT NULL,"
		" (SELECT count(*) FROM api_browsers b WHERE b.user_id = u.id) FROM api_users u ORDER BY u.name, u.id"
	).fetchall():
		identifier, name, role, disabled_at, created_at, authenticator, browsers = row
		assert isinstance(identifier, int)
		assert isinstance(name, str)
		assert isinstance(role, str)
		assert (disabled_at is None) or (isinstance(disabled_at, datetime))
		assert isinstance(created_at, datetime)
		found.append(User(identifier, name, role, disabled_at, created_at, bool(authenticator), int(browsers)))
	return found


def set_authenticator(connection: Connection, identifier: int, secret: str, key: str | None) -> None:
	"""La clé de l'application d'authentification du compte (https://github.com/dascritch/machincast/issues/601), chiffrée
	par key, la clé parameters.key ; lève MissingSecretKey sans elle (https://github.com/dascritch/machincast/issues/1156)."""
	sealed = seal(connection, secret, key)
	connection.execute("UPDATE api_users SET totp_secret = %s WHERE id = %s", (sealed, identifier))


def remove_authenticator(connection: Connection, identifier: int) -> None:
	"""Le compte n'a plus d'application d'authentification."""
	connection.execute("UPDATE api_users SET totp_secret = NULL WHERE id = %s", (identifier,))


def forget_browsers(connection: Connection, identifier: int) -> int:
	"""Les navigateurs connus du compte, oubliés : sa prochaine connexion repasse la première connexion
	(https://github.com/dascritch/machincast/issues/601). Leur nombre."""
	return connection.execute("DELETE FROM api_browsers WHERE user_id = %s", (identifier,)).rowcount


def name_taken(connection: Connection, name: str) -> bool:
	"""Un compte porte déjà ce nom."""
	return connection.execute("SELECT 1 FROM api_users WHERE name = %s", (name,)).fetchone() is not None


def create(connection: Connection, name: str, password_hash: str, role: str) -> int:
	"""Un nouveau compte, actif ; son identifiant."""
	row = connection.execute(
		"INSERT INTO api_users (name, password_hash, role) VALUES (%s, %s, %s) RETURNING id",
		(name, password_hash, role),
	).fetchone()
	assert row is not None
	identifier = row[0]
	assert isinstance(identifier, int)
	return identifier


def set_role(connection: Connection, identifier: int, role: str) -> None:
	connection.execute("UPDATE api_users SET role = %s WHERE id = %s", (role, identifier))


def end_sessions(connection: Connection, identifier: int) -> int:
	"""Toutes les sessions du compte, valides comme à valider, deviennent invalides ; leur nombre."""
	return connection.execute(
		"UPDATE api_sessions SET state = 'invalid', code = NULL, ended_at = clock_timestamp()"
		" WHERE user_id = %s AND state <> 'invalid'",
		(identifier,),
	).rowcount


def set_password(connection: Connection, identifier: int, password_hash: str) -> int:
	"""Le nouveau mot de passe, qui met fin aux sessions du compte : un mot de passe qui a fuité cesse aussitôt de
	servir (https://github.com/dascritch/machincast/issues/548). Le nombre de sessions terminées."""
	connection.execute("UPDATE api_users SET password_hash = %s WHERE id = %s", (password_hash, identifier))
	# Ses navigateurs connus aussi : ils repassent la première connexion (https://github.com/dascritch/machincast/issues/601).
	forget_browsers(connection, identifier)
	return end_sessions(connection, identifier)


def set_disabled(connection: Connection, identifier: int, *, disabled: bool) -> int:
	"""Désactive le compte, à l'heure de la base, et met fin à ses sessions : le réactiver n'en fait revivre aucune
	(https://github.com/dascritch/machincast/issues/548) ; ou le réactive. Le nombre de sessions terminées."""
	if disabled:
		connection.execute(
			"UPDATE api_users SET disabled_at = clock_timestamp() WHERE id = %s AND disabled_at IS NULL", (identifier,)
		)
		forget_browsers(connection, identifier)
		return end_sessions(connection, identifier)
	connection.execute("UPDATE api_users SET disabled_at = NULL WHERE id = %s", (identifier,))
	return 0


def delete(connection: Connection, identifier: int) -> None:
	connection.execute("DELETE FROM api_users WHERE id = %s", (identifier,))


# ─── Sessions (https://github.com/dascritch/machincast/issues/539) ───


class Pending(NamedTuple):
	"""Une connexion à distance, à valider au pupitre."""

	identifier: int
	user: str
	user_agent: str
	address: str
	code: str | None
	"""Le code à donner ; aucun quand l'acceptation au pupitre suffit (https://github.com/dascritch/machincast/issues/600)."""
	validate_before: datetime
	attempts: int = 0
	"""Les codes faux déjà saisis (https://github.com/dascritch/machincast/issues/547)."""
	accepted: bool = False
	"""Acceptée au pupitre : son code peut être donné (https://github.com/dascritch/machincast/issues/547)."""


class Opened(NamedTuple):
	"""Une session d'un compte, telle que la montre l'onglet."""

	identifier: int
	state: str
	origin: str
	created_at: datetime
	limit: datetime | None
	address: str
	user_agent: str


def _expire(connection: Connection) -> None:
	"""Comme le serveur : les sessions dont le délai est passé deviennent invalides."""
	connection.execute(
		"UPDATE api_sessions SET state = 'invalid', code = NULL, ended_at = clock_timestamp()"
		" WHERE (state = 'pending' AND validate_before < clock_timestamp())"
		" OR (state = 'valid' AND expires_at < clock_timestamp())"
	)


def _code(found: object) -> str | None:
	if found is None:
		return None
	return str(found)


def pending(connection: Connection) -> list[Pending]:
	"""Les connexions à valider de comptes actifs, la plus ancienne en tête."""
	_expire(connection)
	found = []
	for row in connection.execute(
		"SELECT s.id, u.name, COALESCE(s.user_agent, ''), COALESCE(host(s.source_ip), ''), s.code,"
		" s.validate_before, s.attempts, s.accepted_at IS NOT NULL FROM api_sessions s JOIN api_users u ON u.id = s.user_id"
		" WHERE s.state = 'pending' AND u.disabled_at IS NULL ORDER BY s.created_at, s.id"
	).fetchall():
		identifier, user, agent, address, code, before, attempts, accepted = row
		assert isinstance(identifier, int)
		assert isinstance(before, datetime)
		found.append(
			Pending(identifier, str(user), str(agent), str(address), _code(code), before, int(attempts), bool(accepted))
		)
	return found


def sessions_of(connection: Connection, user: int) -> list[Opened]:
	"""Les sessions d'un compte, la plus récente en tête ; la limite est celle de la validation, ou de la session."""
	_expire(connection)
	found = []
	for row in connection.execute(
		"SELECT id, state::text, origin::text, created_at,"
		" CASE WHEN state = 'pending' THEN validate_before ELSE expires_at END,"
		" COALESCE(host(source_ip), ''), COALESCE(user_agent, '')"
		" FROM api_sessions WHERE user_id = %s ORDER BY created_at DESC, id DESC",
		(user,),
	).fetchall():
		identifier, state, origin, created_at, limit, address, agent = row
		assert isinstance(identifier, int)
		assert isinstance(created_at, datetime)
		assert (limit is None) or (isinstance(limit, datetime))
		found.append(Opened(identifier, str(state), str(origin), created_at, limit, str(address), str(agent)))
	return found


def accept(connection: Connection, session: int) -> None:
	"""Acceptée au pupitre : la connexion peut recevoir son code (https://github.com/dascritch/machincast/issues/547)."""
	connection.execute(
		"UPDATE api_sessions SET accepted_at = clock_timestamp()"
		" WHERE id = %s AND state = 'pending' AND accepted_at IS NULL",
		(session,),
	)


def invalidate(connection: Connection, session: int) -> None:
	"""Refusée au pupitre, ou invalidée depuis l'onglet : la session ne sert plus."""
	connection.execute(
		"UPDATE api_sessions SET state = 'invalid', code = NULL, ended_at = clock_timestamp()"
		" WHERE id = %s AND state <> 'invalid'",
		(session,),
	)


def create_session(connection: Connection, user: int, token_hash: str, hours: int) -> None:
	"""Une session générée au pupitre, pour l'API : valide aussitôt, pour hours heures. Un seul instant pour la
	validation et la fin : elle dure exactement hours (https://github.com/dascritch/machincast/issues/720)."""
	connection.execute(
		"INSERT INTO api_sessions (user_id, token_hash, origin, state, validated_at, expires_at)"
		" SELECT %s, %s, 'interface', 'valid', moment.now, moment.now + make_interval(hours => %s)"
		" FROM (SELECT clock_timestamp() AS now) moment",
		(user, token_hash, hours),
	)
