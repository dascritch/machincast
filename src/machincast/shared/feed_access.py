"""L'accès au flux d'un feed : son authentification (https://github.com/dascritch/machincast/issues/804), et ses
adresses de secours (https://github.com/dascritch/machincast/issues/805).

Elle se range dans les propriétés du feed (feeds.properties, clé AUTHENTICATION), sans colonne à elle
(doc/fr/regles/base-de-donnees.md, Propriétés) : sa sorte, BASIC (compte et mot de passe, HTTP Basic ou Digest) ou
HEADER (un en-tête HTTP, « Authorization: Bearer … »), le compte ou le nom de l'en-tête, et son secret, le mot de passe
ou la valeur de l'en-tête, chiffré par pgcrypto avec la clé parameters.key de machincast.toml, comme les secrets des
paramètres (machincast.shared.parameters), puis mis en texte ASCII (armor). La clé n'est jamais en base.

Machin player, la pré-écoute et la fiche d'un feed la lisent par read_authentication ; GStreamer la reçoit de
machincast.stream_access.
"""

from dataclasses import dataclass
from typing import Any

import psycopg
from psycopg.rows import TupleRow

from machincast.shared import queries
from machincast.shared.parameters import MissingSecretKey, WrongSecretKey
from machincast.shared.result import Err, Ok, Result

Connection = psycopg.Connection[TupleRow]

FALLBACK_URLS = "fallback_urls"
"""La clé des adresses de secours dans les propriétés d'un feed : une liste, essayée dans l'ordre quand son adresse
ne donne aucun son."""
AUTHENTICATION = "authentication"
"""La clé de l'authentification dans les propriétés d'un feed."""
NONE, BASIC, HEADER = "none", "basic", "header"
KINDS = (NONE, BASIC, HEADER)
DEFAULT_HEADER = "Authorization"
SCOPE = "feeds"
"""Le nom que donne WrongSecretKey à ces secrets."""


@dataclass(frozen=True)
class Authentication:
	"""L'authentification d'un flux, son secret en clair : vide sans clé pour le déchiffrer."""

	kind: str
	user: str = ""
	"""Le compte, pour BASIC."""
	header: str = ""
	"""Le nom de l'en-tête, pour HEADER."""
	secret: str = ""
	"""Le mot de passe, ou la valeur de l'en-tête."""


@dataclass(frozen=True)
class Stored:
	"""L'authentification telle qu'elle est en base : son secret chiffré, None sans secret."""

	kind: str = NONE
	user: str = ""
	header: str = ""
	sealed: str | None = None


def stored(properties: object) -> Stored:
	"""L'authentification des propriétés d'un feed ; NONE sans elle, ou mal formée."""
	if not isinstance(properties, dict):
		return Stored()
	found = properties.get(AUTHENTICATION)
	if (not isinstance(found, dict)) or (found.get("kind") not in (BASIC, HEADER)):
		return Stored()
	sealed = found.get("secret")
	if not isinstance(sealed, str):
		sealed = None
	return Stored(str(found["kind"]), str(found.get("user", "")), str(found.get("header", "")), sealed)


def unseal(connection: Connection, sealed: str | None, key: str | None) -> Result[str, WrongSecretKey]:
	"""Le secret en clair : Ok vide sans secret ou sans clé, Err(WrongSecretKey) pour une clé qui ne le déchiffre pas.
	La transaction reste utilisable."""
	if (sealed is None) or (key is None):
		return Ok("")
	try:
		with connection.transaction():
			line = queries.unseal(connection, sealed, key)
	except psycopg.Error:
		return Err(WrongSecretKey(SCOPE))
	if line is None:
		return Ok("")
	return Ok(str(line[0]))


def read_authentication(
	connection: Connection, properties: object, key: str | None
) -> Result[Authentication | None, WrongSecretKey]:
	"""L'authentification du feed, son secret déchiffré : Ok(None) sans authentification, Err(WrongSecretKey) pour une
	clé qui ne déchiffre pas le secret."""
	found = stored(properties)
	if found.kind == NONE:
		return Ok(None)
	match unseal(connection, found.sealed, key):
		case Ok(value=secret):
			return Ok(Authentication(found.kind, found.user, found.header, secret))
		case Err(error=error):
			return Err(error)


def without_key(properties: object) -> Authentication | None:
	"""L'authentification du feed, sans son secret : vide, pour un flux dont la clé ne déchiffre pas le secret."""
	found = stored(properties)
	if found.kind == NONE:
		return None
	return Authentication(found.kind, found.user, found.header, "")


def with_authentication(
	connection: Connection, properties: dict[str, Any], wanted: Authentication | None, key: str | None
) -> dict[str, Any]:
	"""Les propriétés du feed avec cette authentification : un secret vide garde celui en base ; un secret à écrire
	sans clé lève MissingSecretKey. None la retire."""
	result = dict(properties)
	if (wanted is None) or (wanted.kind == NONE):
		result.pop(AUTHENTICATION, None)
		return result
	sealed = stored(properties).sealed
	if wanted.secret != "":
		if key is None:
			raise MissingSecretKey
		line = queries.seal(connection, wanted.secret, key)
		assert line is not None
		sealed = str(line[0])
	entry: dict[str, Any] = {"kind": wanted.kind}
	if wanted.kind == BASIC:
		entry["user"] = wanted.user
	if wanted.kind == HEADER:
		entry["header"] = wanted.header
	if sealed is not None:
		entry["secret"] = sealed
	result[AUTHENTICATION] = entry
	return result


def fallback_urls(properties: object) -> tuple[str, ...]:
	"""Les adresses de secours des propriétés d'un feed, dans l'ordre ; aucune sans elles, ou mal formées."""
	if not isinstance(properties, dict):
		return ()
	found = properties.get(FALLBACK_URLS)
	if not isinstance(found, list):
		return ()
	urls = []
	for url in found:
		if (isinstance(url, str)) and (url.strip() != ""):
			urls.append(url.strip())
	return tuple(urls)


def with_fallback_urls(properties: dict[str, Any], urls: tuple[str, ...]) -> dict[str, Any]:
	"""Les propriétés du feed avec ces adresses de secours ; aucune les retire."""
	result = dict(properties)
	result.pop(FALLBACK_URLS, None)
	if urls != ():
		result[FALLBACK_URLS] = list(urls)
	return result
