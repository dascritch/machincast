"""Le port de la recherche : ce que l'onglet Recherche et le tableau des sonores demandent à la base
(https://github.com/dascritch/machincast/issues/1005).

Les deux tableaux font la même recherche : celui des sonores a un critère de plus, le genre cherché. Un nouveau critère
est un champ de plus de Criteria. L'adaptateur est machincast.interface.search_postgres, la doublure des tests
tests.doubles.search.
"""

import threading
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import timedelta
from enum import Enum, auto
from typing import Protocol

from machincast.shared.result import Result


class Column(Enum):
	"""Ce qui trie une recherche."""

	CATEGORY = auto()
	"""Les événements, les séquences, les banques, puis les sonores."""
	NAME = auto()
	PUBLIC_NAME = auto()
	ANOMALY = auto()
	ARTIST = auto()
	TITLE = auto()
	TYPE = auto()
	STATE = auto()
	DURATION = auto()
	ADDRESS = auto()


@dataclass(frozen=True)
class Criteria:
	"""Ce qui est cherché, et l'ordre où le rendre."""

	text: str = ""
	"""Cherché sans tenir compte des majuscules ni des accents ; vide, il trouve tout."""
	category: str | None = None
	"""« sound » : les seuls sonores, le texte cherché dans toutes les colonnes de leur tableau. None : les événements,
	les séquences, les banques et les sonores, par leurs noms."""
	sort: Column | None = None
	"""None : l'ordre d'avant tout clic sur un titre de colonne."""
	descending: bool = False


@dataclass(frozen=True)
class Found:
	"""Un élément trouvé ; ce qui suit son nom public n'est rempli que pour un sonore."""

	category: str
	identifier: int
	name: str
	"""Le nom interne ; pour un sonore, son artiste et son titre."""
	public_name: str = ""
	artist: str = ""
	title: str = ""
	sound_type: str = ""
	state: str = ""
	audit_requested: bool = False
	duration: timedelta | None = None
	address: str = ""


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
	"""Parmi eux, les sonores erronés ou non supportés."""
	overall: int = 0
	"""Tous les éléments du genre cherché, trouvés ou non ; 0 sans genre."""


@dataclass(frozen=True)
class Words:
	"""Les textes que le tableau des sonores montre à la place des valeurs de la base, dans la langue de l'interface : il
	se cherche et se trie sur ce qui se lit."""

	types: Mapping[str, tuple[str, ...]]
	"""Pour un type de sonore, son nom, puis ce que sa ligne montre d'autre : la durée d'un stream."""
	states: Mapping[tuple[str, bool], tuple[str, ...]]
	"""Pour un état, avec ou sans audit demandé, son nom, puis le signe d'une anomalie."""


class SearchRepository(Protocol):
	def page(
		self, criteria: Criteria, limit: int | None, after: After | None, stop: threading.Event
	) -> Result[FoundPage, str]:
		"""La première page de ce qui est trouvé, ou celle qui suit after, dans l'ordre demandé ; sans limite, tout le
		reste. stop, posé d'un autre fil, arrête la recherche en cours. Err dit pourquoi elle n'a pas abouti."""
		...
