"""Les filtres d'un tableau (https://github.com/dascritch/machincast/issues/827), sans Qt ni base : ce que l'affichage,
l'export et les requêtes ont de commun.

Un filtre montre seulement (keeps), ou cache, les lignes dont une colonne répond à sa valeur. Un tableau garde les lignes
qui répondent à tous ses filtres. Les textes sont dans machincast.interface.filter_words.
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from enum import StrEnum


class Operator(StrEnum):
	IS = "is"
	"""La valeur même ; vide, rien n'est renseigné."""
	INSIDE = "inside"
	"""Un dossier, et ceux qu'il contient."""


@dataclass(frozen=True)
class Filter:
	column: str
	"""La colonne, par sa clé : « artist », « bank »…"""
	value: str
	keeps: bool = True
	"""Montre seulement ce qui répond ; faux, le cache."""
	operator: Operator = Operator.IS
	label: str = field(default="", compare=False)
	"""La valeur telle qu'elle se lit, quand elle n'est pas son propre texte : le nom d'un dossier."""


def added(filters: tuple[Filter, ...], new: Filter) -> tuple[Filter, ...]:
	"""Les filtres, avec celui-ci en dernier. Il remplace son contraire, et un « seulement » remplace celui de la même
	colonne : une ligne n'y a qu'une valeur."""

	def replaced(old: Filter) -> bool:
		same = (old.column, old.operator) == (new.column, new.operator)
		return (same) and ((old.value == new.value) or ((old.keeps) and (new.keeps)))

	return (*(old for old in filters if not replaced(old)), new)


COMPARED: Mapping[Operator, Callable[[str, str], bool]] = {Operator.IS: str.__eq__, Operator.INSIDE: str.startswith}


@dataclass(frozen=True)
class Sieve:
	"""Les filtres d'un tableau dont toutes les lignes sont en mémoire."""

	filters: tuple[Filter, ...] = ()

	def keeps(self, values: Mapping[str, object]) -> bool:
		"""values : ce que vaut la ligne, par clé de colonne ; None, rien."""
		return all(_answers(filter_, values) == filter_.keeps for filter_ in self.filters)


def _answers(filter_: Filter, values: Mapping[str, object]) -> bool:
	return COMPARED[filter_.operator](str((values[filter_.column]) or ("")), filter_.value)


def directory(location: str | None) -> list[Filter]:
	"""Le filtre du dossier d'un fichier ; aucun pour un stream, ni sans emplacement."""
	path, slash, _file = ((location) or ("")).rpartition("/")
	if (slash == "") or ("://" in path):
		return []
	return [Filter("location", f"{path}/", operator=Operator.INSIDE, label=path.rpartition("/")[2])]
