"""Les destinations et les publications du plugin « push » (https://github.com/dascritch/machincast/issues/123).

Deux notions, chacune une portée de la table parameters (machincast.shared.parameters) :

- une destination (portée DESTINATIONS) dit où et comment envoyer : son mode d'envoi (machincast_push.transport,
  https://github.com/dascritch/machincast/issues/1138), son adresse, ses tentatives, et les réglages et les secrets
  propres à son mode, gardés sans les connaître ; les secrets sont chiffrés ;
- une publication (portée PUBLICATIONS) dit quoi envoyer, et quand : son déclencheur, les destinations qui la reçoivent,
  et ses documents, chacun un fichier à pousser, rendu d'un template Jinja2 (un document XML, JSON, HTML…), ou lu d'un
  fichier du poste dont le template donne le chemin (une image JPEG) ; tous partent ensemble, à chaque déclenchement,
  vers chacune de ses destinations.

Une destination sert donc à plusieurs publications : une seule adresse reçoit le document de l'antenne et le
calendrier de la grille (https://github.com/dascritch/machincast/issues/303). Un réglage absent ou invalide prend sa
valeur par défaut.
"""

import re
import unicodedata
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from machincast.shared import parameters
from machincast_push import charsets

DESTINATIONS = "push_destination"
PUBLICATIONS = "push_publication"
"""Les portées des destinations et des publications dans la table parameters."""
DEFAULT_TRANSPORT = "http"
"""Le mode d'envoi d'une destination qui n'en dit pas."""
TOLD = "push_told-"
"""Le début de la portée où Machin cast retient, pour une publication d'incidents, « push_told-alerte », le dernier reçu par
chaque destination (https://github.com/dascritch/machincast/issues/687), ou l'heure de son dernier bilan."""
ON_AIR, GRID = "on_air", "grid"
INCIDENT, INCIDENT_END, DAILY = "incident", "incident_end", "daily_incidents"
TRIGGERS = (ON_AIR, GRID, INCIDENT, INCIDENT_END, DAILY)
"""Les déclencheurs : le changement d'événement ou de titre, celui de la grille, relue aussi chaque heure
(https://github.com/dascritch/machincast/issues/303), un incident noté au log
(https://github.com/dascritch/machincast/issues/687), sa fin (https://github.com/dascritch/machincast/issues/395), ou l'heure
du bilan quotidien des incidents (https://github.com/dascritch/machincast/issues/688)."""


@dataclass(frozen=True)
class Lines:
	"""Des lignes du log : celles de ces niveaux, et, à part, celles qui disent la fin d'un incident
	(machincast.shared.log_ends), de tout niveau."""

	levels: tuple[str, ...] = ()
	ends: bool = False


FOLLOWED = {
	INCIDENT: Lines(("incident",)),
	INCIDENT_END: Lines(ends=True),
	DAILY: Lines(("incident", "warning"), ends=True),
}
"""Les lignes du log que dit chaque déclencheur qui le suit."""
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
GAP, LONGEST_GAP = 5, 1440
"""Les minutes entre deux envois d'une publication d'incidents : 5 par défaut, un jour au plus."""
LONGEST_DELAY = 300.0
SLUG_FORBIDDEN = re.compile(r"[^a-z0-9_-]+")
OWN_SETTINGS = ("label", "transport", "url", "attempts", "delay")
"""Les réglages de toute destination ; les autres sont ceux de son mode d'envoi."""


def _own(values: Mapping[str, Any], mode: str) -> Mapping[str, Any]:
	"""Ce que ce mode d'envoi range sous son nom."""
	found = values.get(mode)
	if isinstance(found, dict):
		return found
	return {}


@dataclass(frozen=True)
class Destination:
	"""Où et comment envoyer : name est sa clé en base, label le nom que l'équipe lui donne, « site web »."""

	name: str
	label: str = ""
	transport: str = DEFAULT_TRANSPORT
	url: str = ""
	attempts: int = DEFAULT_ATTEMPTS
	delay: float = DEFAULT_DELAY
	settings: Mapping[str, Any] = field(default_factory=dict)
	"""Les réglages propres à un mode d'envoi, sous leurs clés : seul le mode les connaît, et ils restent quand le plugin du
	mode n'est pas activé."""
	secrets: Mapping[str, Any] = field(default_factory=dict, repr=False)
	"""Vides, sauf pour l'envoi, que Machin cast fait : PushRepository.destination seul les déchiffre."""
	has_secret: bool = False
	kept: Mapping[str, Any] = field(default_factory=dict, compare=False)
	"""Les secrets enregistrés, vrai à la place de chacun : tout ce que la fenêtre en sait."""
	revision: str = field(default="", compare=False)
	"""Change à chaque enregistrement, celui d'un secret compris."""

	def display(self) -> str:
		"""Le nom que l'équipe lui a donné, sinon sa clé."""
		return (self.label) or (self.name)

	def setting(self, name: str) -> str:
		"""Un réglage de son mode d'envoi, un texte ; vide sans lui."""
		return text(self.settings.get(name), "")

	def secret(self, name: str) -> str:
		"""Un secret d'une seule valeur ; vide sans lui."""
		return text(self.secrets.get(name), "")

	def option[T: str | int | bool](self, key: str, default: T) -> T:
		"""Un réglage de son mode d'envoi, rangé sous le nom du mode (machincast_push.panel.FormPanel) ; la valeur par
		défaut s'il manque, ou n'est pas du même type."""
		value = _own(self.settings, self.transport).get(key)
		if type(value) is type(default):
			return value
		return default

	def hidden(self, key: str) -> str:
		"""Un secret de son mode d'envoi, rangé sous le nom du mode ; vide sans lui."""
		return text(_own(self.secrets, self.transport).get(key), "")


def plain_name(filename: str) -> bool:
	"""Un nom de fichier seul, qui reste dans son répertoire : ni chemin, ni fichier caché."""
	return (filename != "") and (Path(filename).name == filename) and (not filename.startswith("."))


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
	gap: int = GAP
	"""Pour une publication d'incidents, les minutes entre deux envois : ceux d'entre-temps partent ensemble."""
	empty: bool = False
	"""Pour le bilan quotidien, l'envoyer aussi quand il n'a rien à dire (https://github.com/dascritch/machincast/issues/688)."""


def text(value: object, default: str) -> str:
	if isinstance(value, str):
		return value
	return default


def choice(value: object, choices: tuple[str, ...], default: str) -> str:
	if value in choices:
		return str(value)
	return default


def _seconds(value: object) -> float:
	if (isinstance(value, (int, float))) and (not isinstance(value, bool)) and (0 <= value <= LONGEST_DELAY):
		return float(value)
	return DEFAULT_DELAY


def _within(value: object, most: int, default: int) -> int:
	"""Un entier de 1 à most ; la valeur par défaut sinon."""
	if (isinstance(value, int)) and (not isinstance(value, bool)) and (1 <= value <= most):
		return value
	return default


def names(value: object) -> tuple[str, ...]:
	if not isinstance(value, list):
		return ()
	return tuple(filter(None, map(str.strip, map(str, value))))


def destination_from(parameter: parameters.Parameter) -> Destination:
	"""La destination d'un paramètre de la portée DESTINATIONS."""
	public = parameter.public
	return Destination(
		name=parameter.name,
		label=text(public.get("label"), "").strip(),
		transport=(text(public.get("transport"), "")) or (DEFAULT_TRANSPORT),
		url=text(public.get("url"), ""),
		attempts=_within(public.get("attempts"), MOST_ATTEMPTS, DEFAULT_ATTEMPTS),
		delay=_seconds(public.get("delay")),
		settings={key: value for key, value in public.items() if key not in OWN_SETTINGS},
		secrets=dict(parameter.secret),
		has_secret=parameter.has_secret,
		revision=str(parameter.updated_at),
	)


def destination_public(destination: Destination) -> dict[str, Any]:
	"""Les réglages en clair de la destination, tels qu'ils s'enregistrent."""
	return {
		**destination.settings,
		"label": destination.label,
		"transport": destination.transport,
		"url": destination.url,
		"attempts": destination.attempts,
		"delay": destination.delay,
	}


def _document(value: object) -> Document | None:
	if not isinstance(value, dict):
		return None
	filename = text(value.get("filename"), "").strip()
	if filename == "":
		return None
	return Document(
		filename=filename,
		template=text(value.get("template"), ""),
		source=choice(value.get("source"), SOURCES, TEMPLATE),
		content_type=text(value.get("content_type"), "application/xml"),
		encoding=choice(value.get("encoding"), ENCODINGS, "utf-8"),
		escaping=choice(value.get("escaping"), ESCAPINGS, MINIMAL_ESCAPING),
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
		trigger=choice(public.get("trigger"), TRIGGERS, ON_AIR),
		destinations=names(public.get("destinations")),
		documents=tuple(documents),
		days=_within(public.get("days"), MOST_GRID_DAYS, GRID_DAYS),
		reruns=public.get("reruns") is True,
		gap=_within(public.get("gap"), LONGEST_GAP, GAP),
		empty=public.get("empty") is True,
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
		"gap": publication.gap,
		"empty": publication.empty,
	}


def senders(publications: Iterable[Publication], destination: str) -> list[str]:
	"""Les noms des publications qui envoient à cette destination."""
	found = []
	for publication in publications:
		if destination in publication.destinations:
			found.append(publication.name)
	return sorted(found)
