"""Le port de la recherche : ce que l'onglet Recherche et les listes demandent à la base
(https://github.com/dascritch/machincast/issues/1005, https://github.com/dascritch/machincast/issues/1009).

Tous ces tableaux font la même recherche : une liste a un critère de plus, le genre cherché. Un nouveau critère est un
champ de plus de Criteria. L'adaptateur est machincast.interface.search_postgres, la doublure des tests
tests.doubles.search.
"""

import threading
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum, auto
from typing import Protocol

from machincast.interface.filters import Filter
from machincast.shared.result import Result


class Column(Enum):
	"""Ce qui trie une recherche. Une cellule vide reste à la fin, dans les deux sens, sauf dans la liste des sonores."""

	CATEGORY = auto()
	"""Les événements, les séquences, les banques, puis les sonores."""
	NAME = auto()
	PUBLIC_NAME = auto()
	ANOMALY = auto()
	"""Les lignes saines, puis celles en anomalie."""
	PROBLEM = auto()
	"""Le texte de l'anomalie, dans la dernière colonne des séquences et des événements."""
	ARTIST = auto()
	TITLE = auto()
	TYPE = auto()
	STATE = auto()
	DURATION = auto()
	ADDRESS = auto()
	MODE = auto()
	NO_REPEAT = auto()
	DIRECTORY = auto()
	PRIORITY = auto()
	"""Du plus important au moins important (https://github.com/dascritch/machincast/issues/272)."""
	START = auto()
	"""Les événements qui reviennent, par l'heure, puis les événements ponctuels, par la date
	(https://github.com/dascritch/machincast/issues/668)."""
	END = auto()
	RECURRENCE = auto()
	"""Les jours, dans l'ordre de la semaine, puis ce qu'en dit un plugin."""
	NEXT_BROADCAST = auto()
	STREAMS = auto()
	CREATED = auto()
	"""La création d'un sonore, ses banques et ses diffusions (https://github.com/dascritch/machincast/issues/1031) :
	un élément qui n'en a pas reste à la fin."""
	BANKS = auto()
	PLAYS = auto()


@dataclass(frozen=True)
class Tagging:
	"""Les seuls sonores qui portent une étiquette (https://github.com/dascritch/machincast/issues/1099)."""

	tag: int | None
	"""Son identifiant ; None : ceux qui n'en ont aucune."""


@dataclass(frozen=True)
class Criteria:
	"""Ce qui est cherché, et l'ordre où le rendre."""

	text: str = ""
	"""Cherché sans tenir compte des majuscules ni des accents ; vide, il trouve tout."""
	category: str | None = None
	"""« sound », « bank », « sequence », « event » ou « feed » : les seuls éléments de ce genre, le texte cherché dans
	toutes les colonnes de leur liste. None : les événements, les séquences, les banques et les sonores, par leurs noms."""
	sort: Column | int | None = None
	"""Un nombre : la colonne d'un plugin, par son rang. None : l'ordre d'avant tout clic sur un titre de colonne."""
	descending: bool = False
	among: Sequence[int] | None = None
	"""Les seuls éléments où chercher, par identifiant ; None, tous."""
	reading: int = 0
	"""Le numéro de la lecture de la liste, qui change quand elle se relit : tant qu'il reste le même, les notes (Note)
	déjà lues servent encore."""
	tagging: Tagging | None = None
	"""None : tous les éléments, sonores ou non, étiquetés ou non."""
	filters: tuple[Filter, ...] = ()
	"""Les filtres des colonnes (https://github.com/dascritch/machincast/issues/827) : un élément répond à tous."""


@dataclass(frozen=True)
class Found:
	"""Un élément trouvé."""

	category: str
	identifier: int
	name: str
	"""Le nom interne ; pour un sonore, son artiste et son titre."""
	public_name: str = ""
	problem: str = ""
	"""Ce qui ne va pas, par son code (Words) ; rien pour un élément sain."""
	state: str = ""
	"""L'état d'un sonore."""
	audit_requested: bool = False
	columns: tuple[str, ...] = ()
	"""Les colonnes des plugins ; aucune si rien n'y est."""
	created_at: datetime | None = None
	"""L'arrivée d'un sonore dans MachinCast ; None pour un autre élément, ou si elle n'est pas connue."""
	banks: str = ""
	"""Les banques d'un sonore, par leur nom interne : « Jour, Nuit »."""
	plays: int | None = None
	"""Les diffusions d'un sonore depuis toujours ; None pour un autre élément."""
	artist: str = ""
	title: str = ""
	"""Ceux d'un sonore."""


@dataclass(frozen=True)
class FoundSound(Found):
	sound_type: str = ""
	duration: timedelta | None = None
	address: str = ""


@dataclass(frozen=True)
class FoundBank(Found):
	mode: str = ""
	no_repeat: bool = False
	directory: str = ""
	"""Le premier de ses répertoires, par ordre alphabétique."""
	refused: int = 0
	"""Ses sonores erronés ou non supportés."""


@dataclass(frozen=True)
class FoundEvent(Found):
	priority: str = ""
	start: str = ""
	"""L'heure seule, « 20:00 », pour un événement qui revient, dont la date ne dit rien
	(https://github.com/dascritch/machincast/issues/668) ; la date et l'heure sinon, « 2026-10-18 20:00 »."""
	end: str = ""
	recurrence: str = ""
	next_broadcast: str = ""


@dataclass(frozen=True)
class FoundFeed(Found):
	address: str = ""
	streams: int = 0
	"""Les streams qui le suivent."""


@dataclass(frozen=True)
class After:
	"""Le dernier élément lu : la page suivante commence après lui, où qu'il soit alors
	(https://github.com/dascritch/machincast/issues/567)."""

	category: str
	identifier: int
	read: int
	"""Le nombre d'éléments lus : la page commence après eux quand le dernier ne se trouve plus."""


@dataclass(frozen=True)
class FoundPage:
	results: list[Found]
	total: int = 0
	"""Tous les éléments trouvés, pas seulement ceux de la page."""
	anomalies: int = 0
	"""Parmi eux, ceux en anomalie."""
	overall: int = 0
	"""Tous les éléments du genre cherché, trouvés ou non ; 0 sans genre."""


Words = Mapping[str, tuple[str, ...]]
"""Les textes que les listes montrent à la place des valeurs de la base, dans la langue de l'interface, par code :
« mode random » donne « aléatoire ». Une liste se cherche par tous les textes d'une valeur, et se trie par le premier."""


@dataclass(frozen=True)
class Note:
	"""Ce qu'une liste montre d'un élément et que la base ne sait pas
	(https://github.com/dascritch/machincast/issues/1009)."""

	recurrence: str = ""
	recurrence_key: str = ""
	"""Ce qui trie la récurrence ; de même, next_key trie la prochaine diffusion."""
	next_broadcast: str = ""
	next_key: str = ""
	replaces_items: bool = False
	"""Un plugin joue le créneau de l'événement à la place de sa liste : vide, elle n'est pas une anomalie."""
	columns: tuple[str, ...] = ()
	"""Une valeur par colonne des plugins, dans leur ordre."""


class SearchRepository(Protocol):
	def page(
		self, criteria: Criteria, limit: int | None, after: After | None, stop: threading.Event
	) -> Result[FoundPage, str]:
		"""La première page de ce qui est trouvé, ou celle qui suit after, dans l'ordre demandé ; sans limite, tout le
		reste. stop, posé d'un autre fil, arrête la recherche en cours. Err dit pourquoi elle n'a pas abouti."""
		...
