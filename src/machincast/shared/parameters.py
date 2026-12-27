"""Les paramètres en base, leurs secrets chiffrés (https://github.com/dascritch/machincast/issues/123).

La table parameters a une ligne par portée, le plugin (« push »), et par nom, ce qu'il règle (le canal « rds_fm ») :
ses réglages en clair, un objet JSON, et ses secrets, un objet JSON chiffré par pgcrypto avec la clé parameters.key de
machincast.toml, que la base ne garde jamais. Machin player les lit ; Machin interface et l'installation les écrivent,
au rôle de l'interface (machincast.parameters_file pour l'import depuis machincast.toml).

Un enregistrement garde les secrets qu'il ne change pas : il ne donne que ceux qui changent, un secret à None étant
retiré. Sans clé, les réglages en clair se lisent et s'écrivent, les secrets restent tels quels, et en écrire un est
refusé (MissingSecretKey) ; une clé qui ne déchiffre pas les secrets en base est refusée (WrongSecretKey), sans rien
lire ni écrire. Les requêtes sont dans machincast.shared.queries ; l'appelant ouvre la transaction.
"""

import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

import psycopg
from psycopg.rows import TupleRow

from machincast.i18n import _
from machincast.shared import queries

Connection = psycopg.Connection[TupleRow]


class MissingSecretKey(Exception):
	"""Un secret à écrire, sans clé : parameters.key manque dans machincast.toml."""

	def __init__(self) -> None:
		super().__init__(
			_(
				"no key to encrypt the secrets: the key parameters.key is missing from machincast.toml, ./install.sh"
				" writes one"
			)
		)


class WrongSecretKey(Exception):
	"""La clé de machincast.toml ne déchiffre pas les secrets en base : ce n'est pas celle qui les a chiffrés."""

	def __init__(self, scope: str) -> None:
		super().__init__(
			_(
				"the key parameters.key of machincast.toml does not decrypt the secrets of “{scope}”: it is not the key"
				" that encrypted them"
			).format(scope=scope)
		)


@dataclass(frozen=True)
class Parameter:
	"""Un paramètre : ses réglages en clair, et ses secrets, vides sans clé (has_secret dit s'il en a en base)."""

	scope: str
	name: str
	public: dict[str, Any] = field(default_factory=dict)
	secret: dict[str, Any] = field(default_factory=dict, repr=False)
	has_secret: bool = False
	updated_at: datetime | None = field(default=None, compare=False)
	"""Son dernier enregistrement."""


def _object(value: object) -> dict[str, Any]:
	if isinstance(value, dict):
		return dict(value)
	return {}


def _read(connection: Connection, scope: str, name: str | None, key: str | None) -> list[Parameter]:
	try:
		with connection.transaction():
			rows = queries.parameters(connection, scope, name, key)
	except psycopg.errors.ExternalRoutineInvocationException:
		raise WrongSecretKey(scope) from None
	found = []
	for found_name, public, has_secret, secret, updated_at in rows:
		found.append(
			Parameter(
				scope=scope,
				name=str(found_name),
				public=_object(public),
				secret=_object(secret),
				has_secret=bool(has_secret),
				updated_at=updated_at,
			)
		)
	return found


def read_scope(connection: Connection, scope: str, key: str | None) -> list[Parameter]:
	"""Les paramètres de la portée, par nom ; sans clé, sans leurs secrets."""
	return _read(connection, scope, None, key)


def read(connection: Connection, scope: str, name: str, key: str | None) -> Parameter | None:
	"""Le paramètre, ou None s'il n'existe pas."""
	found = _read(connection, scope, name, key)
	if found == []:
		return None
	return found[0]


def kept(connection: Connection, scope: str, key: str | None) -> dict[str, dict[str, Any]]:
	"""Les secrets enregistrés de chaque paramètre de la portée, sans leurs valeurs, qui restent dans PostgreSQL : vrai à
	la place de chacune (https://github.com/dascritch/machincast/issues/1153). Pour un écran, qui dit seulement qu'un secret
	est là ; rien sans clé."""
	if key is None:
		return {}
	try:
		with connection.transaction():
			rows = queries.kept_secrets(connection, scope, key)
	except psycopg.errors.ExternalRoutineInvocationException:
		raise WrongSecretKey(scope) from None
	return {str(name): _object(names) for name, names in rows}


def merged(existing: Mapping[str, Any], changes: Mapping[str, Any]) -> dict[str, Any]:
	"""Ces secrets, une fois changés : un secret à None est retiré, un groupe de secrets change de même, un à un."""
	found = {**existing, **changes}
	for name, value in changes.items():
		if isinstance(value, dict):
			found[name] = merged(_object(existing.get(name)), value)
	return {name: value for name, value in found.items() if value is not None}


def _secret_changes(changes: Mapping[str, Any]) -> bool:
	"""Les changements donnent-ils un secret à écrire, et pas seulement à retirer ?"""
	return any(value is not None for value in changes.values())


def write(
	connection: Connection,
	identity: tuple[str, str],
	public: Mapping[str, Any],
	secret_changes: Mapping[str, Any],
	key: str | None,
) -> None:
	"""Écrit le paramètre, ses réglages en clair remplacés ; ses secrets changent selon secret_changes, un secret à None
	retiré, les autres gardés. Sans clé, les secrets en base restent tels quels, et en écrire un lève MissingSecretKey."""
	scope, name = identity
	public_text = json.dumps(dict(public), ensure_ascii=False)
	if key is None:
		if _secret_changes(secret_changes):
			raise MissingSecretKey
		queries.save_parameter(connection, identity, public_text, None)
		return
	existing = read(connection, scope, name, key)
	stored: dict[str, Any] = {}
	if existing is not None:
		stored = existing.secret
	secrets = merged(stored, secret_changes)
	secret_text = None
	if secrets != {}:
		secret_text = json.dumps(secrets, ensure_ascii=False)
	queries.save_parameter(connection, identity, public_text, (secret_text, key))


def delete(connection: Connection, scope: str, name: str) -> None:
	queries.delete_parameter(connection, scope, name)
