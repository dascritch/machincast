"""Les canaux du plugin « push » (https://github.com/dascritch/machincast/issues/123).

Chaque canal est un paramètre de la portée « push » de la table parameters (machincast.shared.parameters) : son nom est
celui du paramètre ; ses réglages en clair, PUBLIC_KEYS, et ses secrets, chiffrés : password et token, et headers, la
valeur de chaque en-tête libre, par son nom. Un réglage absent ou invalide prend sa valeur par défaut.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

import psycopg
from psycopg.rows import TupleRow

from machincast.shared import parameters

Connection = psycopg.Connection[TupleRow]

SCOPE = "push"
"""La portée des canaux dans la table parameters."""
NONE, BASIC, BEARER, HEADERS = "none", "basic", "bearer", "headers"
AUTHENTICATIONS = (NONE, BASIC, BEARER, HEADERS)
METHODS = ("POST", "PUT")
HTTP, IMPLANT = "http", "implant"
TRANSPORTS = (HTTP, IMPLANT)
"""Les modes d'envoi : HTTP, ou l'implant PHP du plugin (https://github.com/dascritch/machincast/issues/665)."""
ENCODINGS = ("utf-8", "iso-8859-15", "iso-8859-1", "windows-1252", "ascii")
DEFAULT_ATTEMPTS = 3
DEFAULT_DELAY = 10.0
"""L'attente entre deux tentatives, en secondes : 3 tentatives séparées de 10 secondes par défaut."""
MOST_ATTEMPTS = 10
LONGEST_DELAY = 300.0
PASSWORD, TOKEN = "password", "token"
"""Les secrets d'un canal, avec headers, la valeur de chaque en-tête libre."""
SECRET_HEADERS = "headers"
PRIVATE_KEY, IMPLANT_TOKEN = "private_key", "implant_token"
"""Les secrets de l'implant PHP : sa clé privée Ed25519 et son jeton."""


@dataclass(frozen=True)
class Channel:
	"""Un canal : où et comment envoyer le document que rend son template."""

	name: str
	enabled: bool = True
	transport: str = HTTP
	url: str = ""
	method: str = "POST"
	content_type: str = "application/json"
	encoding: str = "utf-8"
	authentication: str = NONE
	username: str = ""
	headers: tuple[str, ...] = ()
	"""Les noms des en-têtes libres ; leurs valeurs sont des secrets."""
	attempts: int = DEFAULT_ATTEMPTS
	delay: float = DEFAULT_DELAY
	template: str = ""
	filename: str = ""
	"""Le fichier que l'implant PHP dépose, à côté de lui."""
	implant: str = ""
	"""Le nom du script de l'implant PHP généré pour le canal."""
	public_key: str = ""
	"""Sa clé publique Ed25519, en base64, que le script embarque."""
	secrets: Mapping[str, Any] = field(default_factory=dict)
	has_secret: bool = False


def _text(value: object, default: str) -> str:
	if isinstance(value, str):
		return value
	return default


def _choice(value: object, choices: tuple[str, ...], default: str) -> str:
	if value in choices:
		return str(value)
	return default


def _count(value: object) -> int:
	if (isinstance(value, int)) and (not isinstance(value, bool)) and (1 <= value <= MOST_ATTEMPTS):
		return value
	return DEFAULT_ATTEMPTS


def _seconds(value: object) -> float:
	if (isinstance(value, (int, float))) and (not isinstance(value, bool)) and (0 <= value <= LONGEST_DELAY):
		return float(value)
	return DEFAULT_DELAY


def _names(value: object) -> tuple[str, ...]:
	found: list[str] = []
	if isinstance(value, list):
		for name in value:
			if (isinstance(name, str)) and (name.strip() != ""):
				found.append(name.strip())
	return tuple(found)


def from_parameter(parameter: parameters.Parameter) -> Channel:
	"""Le canal d'un paramètre de la portée « push » ; un réglage absent ou invalide prend sa valeur par défaut."""
	public = parameter.public
	enabled = public.get("enabled", True)
	return Channel(
		name=parameter.name,
		enabled=(enabled is not False),
		transport=_choice(public.get("transport"), TRANSPORTS, HTTP),
		url=_text(public.get("url"), ""),
		method=_choice(public.get("method"), METHODS, "POST"),
		content_type=_text(public.get("content_type"), "application/json"),
		encoding=_choice(public.get("encoding"), ENCODINGS, "utf-8"),
		authentication=_choice(public.get("authentication"), AUTHENTICATIONS, NONE),
		username=_text(public.get("username"), ""),
		headers=_names(public.get("headers")),
		attempts=_count(public.get("attempts")),
		delay=_seconds(public.get("delay")),
		template=_text(public.get("template"), ""),
		filename=_text(public.get("filename"), ""),
		implant=_text(public.get("implant"), ""),
		public_key=_text(public.get("public_key"), ""),
		secrets=dict(parameter.secret),
		has_secret=parameter.has_secret,
	)


def public_part(channel: Channel) -> dict[str, Any]:
	"""Les réglages en clair du canal, tels qu'ils s'enregistrent."""
	return {
		"enabled": channel.enabled,
		"transport": channel.transport,
		"url": channel.url,
		"method": channel.method,
		"content_type": channel.content_type,
		"encoding": channel.encoding,
		"authentication": channel.authentication,
		"username": channel.username,
		"headers": list(channel.headers),
		"attempts": channel.attempts,
		"delay": channel.delay,
		"template": channel.template,
		"filename": channel.filename,
		"implant": channel.implant,
		"public_key": channel.public_key,
	}


def header_values(channel: Channel) -> dict[str, str]:
	"""La valeur de chaque en-tête libre du canal, de ses secrets."""
	values = channel.secrets.get(SECRET_HEADERS, {})
	found: dict[str, str] = {}
	if isinstance(values, dict):
		for name in channel.headers:
			value = values.get(name)
			if isinstance(value, str):
				found[name] = value
	return found


def read_channels(connection: Connection, key: str | None) -> list[Channel]:
	"""Les canaux, par nom ; sans clé, sans leurs secrets."""
	found = []
	for parameter in parameters.read_scope(connection, SCOPE, key):
		found.append(from_parameter(parameter))
	return found
