"""Les destinations et les publications du plugin « push » (https://github.com/dascritch/machincast/issues/123).

Deux notions, chacune une portée de la table parameters (machincast.shared.parameters) :

- une destination (portée DESTINATIONS) dit où et comment envoyer : son mode d'envoi, HTTP ou l'implant PHP
  (https://github.com/dascritch/machincast/issues/665), son adresse, son authentification, ses tentatives ; ses secrets,
  chiffrés : password, token, headers (la valeur de chaque en-tête libre, par son nom), private_key et implant_token ;
- une publication (portée PUBLICATIONS) dit quoi envoyer, et quand : son déclencheur, les destinations qui la reçoivent,
  et ses documents, chacun un fichier à pousser, rendu d'un template Jinja2 (un document XML, JSON, HTML…), ou lu d'un
  fichier du poste dont le template donne le chemin (une image JPEG) ; tous partent ensemble, à chaque déclenchement,
  vers chacune de ses destinations.

Une destination sert donc à plusieurs publications : un seul implant PHP reçoit le document de l'antenne et le
calendrier de la grille (https://github.com/dascritch/machincast/issues/303). Un réglage absent ou invalide prend sa
valeur par défaut.
"""

import re
import unicodedata
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

import psycopg
from psycopg.rows import TupleRow

from machincast.shared import parameters
from machincast_push import charsets
from machincast_push import implant as implants

Connection = psycopg.Connection[TupleRow]

DESTINATIONS = "push_destination"
PUBLICATIONS = "push_publication"
"""Les portées des destinations et des publications dans la table parameters."""
NONE, BASIC, BEARER, HEADERS = "none", "basic", "bearer", "headers"
AUTHENTICATIONS = (NONE, BASIC, BEARER, HEADERS)
METHODS = ("POST", "PUT")
HTTP, IMPLANT, LOCAL = "http", "implant", "local"
TRANSPORTS = (HTTP, IMPLANT, LOCAL)
"""Les modes d'envoi : HTTP, l'implant PHP du plugin (https://github.com/dascritch/machincast/issues/665), ou le test
local, qui écrit les documents dans un répertoire de /tmp, sans rien envoyer (sending.local_directory)."""
ON_AIR, GRID = "on_air", "grid"
TRIGGERS = (ON_AIR, GRID)
"""Les déclencheurs : le changement d'événement ou de titre, ou celui de la grille, relue aussi chaque heure
(https://github.com/dascritch/machincast/issues/303) ; les autres viendront avec leurs tickets."""
TEMPLATE, FILE = "template", "file"
SOURCES = (TEMPLATE, FILE)
"""Ce que rend le template d'un document : le document lui-même, ou le chemin d'un fichier du poste à envoyer tel quel."""
ENCODINGS = charsets.ENCODINGS
"""Les jeux de caractères d'un document (https://github.com/dascritch/machincast/issues/826)."""
NO_ESCAPING, MINIMAL_ESCAPING, EXTENDED_ESCAPING = "none", "minimal", "extended"
ESCAPINGS = (MINIMAL_ESCAPING, NO_ESCAPING, EXTENDED_ESCAPING)
"""Ce que fait le filtre xml d'un document : rien ; échapper « & », « < », « > » et « " », seuls (le défaut) ; ou, de plus,
« ' » et chaque caractère hors de l'ASCII en entité numérique, pour un jeu de caractères qui ne les contient pas."""
DEFAULT_ATTEMPTS = 3
DEFAULT_DELAY = 10.0
"""L'attente entre deux tentatives, en secondes : 3 tentatives séparées de 10 secondes par défaut."""
MOST_ATTEMPTS = 10
GRID_DAYS, MOST_GRID_DAYS = 14, 92
"""Les jours de la grille que publie une publication déclenchée par la grille : 14 par défaut, de 1 à 92
(https://github.com/dascritch/machincast/issues/303)."""
LONGEST_DELAY = 300.0
PASSWORD, TOKEN = "password", "token"
SECRET_HEADERS = "headers"
PRIVATE_KEY, IMPLANT_TOKEN = "private_key", "implant_token"
"""Les secrets de l'implant PHP : sa clé privée Ed25519 et son jeton."""
SLUG_FORBIDDEN = re.compile(r"[^a-z0-9_-]+")
FILE_NAME_PLACEHOLDER = "{filename}"
"""Dans l'adresse d'une destination HTTP, le nom du fichier du document envoyé."""


@dataclass(frozen=True)
class Destination:
	"""Où et comment envoyer : name est sa clé en base, label le nom que l'équipe lui donne, « site web »."""

	name: str
	label: str = ""
	transport: str = HTTP
	url: str = ""
	method: str = "POST"
	authentication: str = NONE
	username: str = ""
	headers: tuple[str, ...] = ()
	"""Les noms des en-têtes libres ; leurs valeurs sont des secrets."""
	attempts: int = DEFAULT_ATTEMPTS
	delay: float = DEFAULT_DELAY
	implant: str = ""
	"""Le nom du script de l'implant PHP généré pour la destination."""
	public_key: str = ""
	"""Sa clé publique Ed25519, en base64, que le script embarque."""
	implant_version: int = 0
	"""La version de l'implant généré pour la destination (https://github.com/dascritch/machincast/issues/781) ; 0 sans
	implant, implant.FIRST_VERSION pour un implant généré avant qu'elle ne soit gardée."""
	secrets: Mapping[str, Any] = field(default_factory=dict)
	has_secret: bool = False

	def display(self) -> str:
		"""Le nom que l'équipe lui a donné, sinon sa clé."""
		return (self.label) or (self.name)

	def outdated(self) -> bool:
		"""Elle envoie par un implant PHP plus ancien que celui que le plugin génère : il est à regénérer, puis à remplacer
		sur le serveur (https://github.com/dascritch/machincast/issues/781)."""
		return (self.transport == IMPLANT) and (self.implant != "") and (self.implant_version < implants.VERSION)


def slug(label: str, taken: Iterable[str]) -> str:
	"""La clé d'un nom donné par l'équipe : « Site web » devient site_web, sans accent ni espace, d'une autre clé que
	celles déjà prises (site_web_2…)."""
	plain = unicodedata.normalize("NFKD", label).encode("ascii", errors="ignore").decode("ascii").lower()
	base = (SLUG_FORBIDDEN.sub("_", plain).strip("_-")) or ("destination")
	found = base
	number = 1
	used = set(taken)
	while found in used:
		number += 1
		found = f"{base}_{number}"
	return found


@dataclass(frozen=True)
class Document:
	"""Un fichier d'une publication : son nom, le template qui le rend, ou qui donne le chemin du fichier à envoyer, son
	type de contenu et son encodage."""

	filename: str
	template: str = ""
	source: str = TEMPLATE
	content_type: str = "application/xml"
	encoding: str = "utf-8"
	escaping: str = MINIMAL_ESCAPING


@dataclass(frozen=True)
class Publication:
	"""Quoi envoyer, quand, et à qui."""

	name: str
	enabled: bool = True
	trigger: str = ON_AIR
	destinations: tuple[str, ...] = ()
	documents: tuple[Document, ...] = ()
	days: int = GRID_DAYS
	"""Pour une publication de la grille, les jours à venir publiés, du début du jour : jusqu'où va la grille, qui part
	du premier jour de la semaine en cours (https://github.com/dascritch/machincast/issues/760)."""
	reruns: bool = False
	"""Pour une publication de la grille, signaler les rediffusions : show.rerun, le début de la session rejouée
	(https://github.com/dascritch/machincast/issues/664) ; sans lui, une rediffusion est une session comme une autre."""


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


def _days(value: object) -> int:
	if (isinstance(value, int)) and (not isinstance(value, bool)) and (1 <= value <= MOST_GRID_DAYS):
		return value
	return GRID_DAYS


def _names(value: object) -> tuple[str, ...]:
	found: list[str] = []
	if isinstance(value, list):
		for name in value:
			if (isinstance(name, str)) and (name.strip() != ""):
				found.append(name.strip())
	return tuple(found)


def _implant_version(value: object, implant: str) -> int:
	"""La version gardée de l'implant ; sans elle, celle d'un implant d'avant qu'elle ne le soit, s'il y en a un."""
	if (isinstance(value, int)) and (not isinstance(value, bool)) and (value >= implants.FIRST_VERSION):
		return value
	if implant == "":
		return 0
	return implants.FIRST_VERSION


def destination_from(parameter: parameters.Parameter) -> Destination:
	"""La destination d'un paramètre de la portée DESTINATIONS."""
	public = parameter.public
	return Destination(
		name=parameter.name,
		label=_text(public.get("label"), "").strip(),
		transport=_choice(public.get("transport"), TRANSPORTS, HTTP),
		url=_text(public.get("url"), ""),
		method=_choice(public.get("method"), METHODS, "POST"),
		authentication=_choice(public.get("authentication"), AUTHENTICATIONS, NONE),
		username=_text(public.get("username"), ""),
		headers=_names(public.get("headers")),
		attempts=_count(public.get("attempts")),
		delay=_seconds(public.get("delay")),
		implant=_text(public.get("implant"), ""),
		public_key=_text(public.get("public_key"), ""),
		implant_version=_implant_version(public.get("implant_version"), _text(public.get("implant"), "")),
		secrets=dict(parameter.secret),
		has_secret=parameter.has_secret,
	)


def destination_public(destination: Destination) -> dict[str, Any]:
	"""Les réglages en clair de la destination, tels qu'ils s'enregistrent."""
	return {
		"label": destination.label,
		"transport": destination.transport,
		"url": destination.url,
		"method": destination.method,
		"authentication": destination.authentication,
		"username": destination.username,
		"headers": list(destination.headers),
		"attempts": destination.attempts,
		"delay": destination.delay,
		"implant": destination.implant,
		"public_key": destination.public_key,
		"implant_version": destination.implant_version,
	}


def _document(value: object) -> Document | None:
	if not isinstance(value, dict):
		return None
	filename = _text(value.get("filename"), "").strip()
	if filename == "":
		return None
	return Document(
		filename=filename,
		template=_text(value.get("template"), ""),
		source=_choice(value.get("source"), SOURCES, TEMPLATE),
		content_type=_text(value.get("content_type"), "application/xml"),
		encoding=_choice(value.get("encoding"), ENCODINGS, "utf-8"),
		escaping=_choice(value.get("escaping"), ESCAPINGS, MINIMAL_ESCAPING),
	)


def publication_from(parameter: parameters.Parameter) -> Publication:
	"""La publication d'un paramètre de la portée PUBLICATIONS ; un document sans nom de fichier est ignoré."""
	public = parameter.public
	documents = []
	given = public.get("documents")
	if isinstance(given, list):
		for value in given:
			found = _document(value)
			if found is not None:
				documents.append(found)
	return Publication(
		name=parameter.name,
		enabled=(public.get("enabled", True) is not False),
		trigger=_choice(public.get("trigger"), TRIGGERS, ON_AIR),
		destinations=_names(public.get("destinations")),
		documents=tuple(documents),
		days=_days(public.get("days")),
		reruns=public.get("reruns") is True,
	)


def publication_public(publication: Publication) -> dict[str, Any]:
	"""Les réglages de la publication, tels qu'ils s'enregistrent : une publication n'a pas de secret."""
	documents = []
	for document in publication.documents:
		documents.append(
			{
				"filename": document.filename,
				"template": document.template,
				"source": document.source,
				"content_type": document.content_type,
				"encoding": document.encoding,
				"escaping": document.escaping,
			}
		)
	return {
		"enabled": publication.enabled,
		"trigger": publication.trigger,
		"destinations": list(publication.destinations),
		"documents": documents,
		"days": publication.days,
		"reruns": publication.reruns,
	}


def header_values(destination: Destination) -> dict[str, str]:
	"""La valeur de chaque en-tête libre de la destination, de ses secrets."""
	values = destination.secrets.get(SECRET_HEADERS, {})
	found: dict[str, str] = {}
	if isinstance(values, dict):
		for name in destination.headers:
			value = values.get(name)
			if isinstance(value, str):
				found[name] = value
	return found


def read_destinations(connection: Connection, key: str | None) -> dict[str, Destination]:
	"""Les destinations, par nom ; sans clé, sans leurs secrets."""
	found = {}
	for parameter in parameters.read_scope(connection, DESTINATIONS, key):
		found[parameter.name] = destination_from(parameter)
	return found


def senders(publications: Iterable[Publication], destination: str) -> list[str]:
	"""Les noms des publications qui envoient à cette destination."""
	found = []
	for publication in publications:
		if destination in publication.destinations:
			found.append(publication.name)
	return sorted(found)


def outdated_destinations(destinations: Iterable[Destination]) -> list[Destination]:
	"""Les destinations dont l'implant PHP est à regénérer, par leur nom
	(https://github.com/dascritch/machincast/issues/781)."""
	found = []
	for destination in destinations:
		if destination.outdated():
			found.append(destination)
	found.sort(key=Destination.display)
	return found


def read_publications(connection: Connection) -> dict[str, Publication]:
	"""Les publications, par nom."""
	found = {}
	for parameter in parameters.read_scope(connection, PUBLICATIONS, None):
		found[parameter.name] = publication_from(parameter)
	return found
