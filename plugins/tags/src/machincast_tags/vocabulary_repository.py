"""Port des types et des étiquettes (https://github.com/dascritch/machincast/issues/1098).

La fenêtre du plugin (machincast_tags.management) l'ouvre le temps d'une lecture ou d'une action. PostgresVocabulary
(machincast_tags.vocabulary_postgres) le réalise ; la suite de contrat (tests/contrat) vérifie aussi la doublure en
mémoire, InMemoryVocabulary.
"""

from dataclasses import dataclass
from typing import Protocol

from machincast.shared.result import Result
from machincast_tags.tag import Kind, Tag


@dataclass(frozen=True)
class KindUse:
	"""Un type, et ses étiquettes, par nom, chacune avec le nombre de sonores, non supprimés, qui la portent."""

	kind: Kind
	tags: tuple[tuple[Tag, int], ...] = ()


@dataclass(frozen=True)
class NameTaken:
	"""Un autre type porte ce nom."""


@dataclass(frozen=True)
class SeveralTags:
	"""Des sonores, non supprimés, portent plusieurs étiquettes d'un type qui n'en accepterait qu'une."""

	sounds: int


type KindRefusal = NameTaken | SeveralTags
GENRE = "Genre"
"""Le type créé pour le genre des fichiers (https://github.com/dascritch/machincast/issues/1100)."""


class VocabularyRepository(Protocol):
	"""Un type réservé à un plugin, et ses étiquettes, se lisent, et ne changent pas."""

	def vocabulary(self) -> list[KindUse]:
		"""Tous les types, par nom, même sans étiquette."""
		...

	def save_kind(self, name: str, kind: Kind) -> Result[None, KindRefusal]:
		"""Donne au type de ce nom ceux de kind : son nom, et s'il n'accepte qu'une étiquette par sonore."""
		...

	def rename(self, tag: Tag, name: str) -> None:
		"""Aucune autre étiquette du type ne porte ce nom : merge les réunit."""
		...

	def merge(self, tag: Tag, into: Tag) -> None:
		"""Donne les sonores de tag à into, une autre du même type, puis supprime tag."""
		...

	def delete(self, tag: Tag) -> None:
		"""Supprime l'étiquette, et la retire de ses sonores."""
		...

	def delete_kind(self, name: str) -> None:
		"""Supprime ce type, s'il n'a pas d'étiquette."""
		...

	def file_genres_kind(self) -> str:
		"""Le nom du type qui reçoit le genre des fichiers ; vide, aucun."""
		...

	def tag_file_genres(self, *, on: bool) -> None:
		"""Le type GENRE, créé s'il manque, reçoit désormais le genre des fichiers ; sinon, plus aucun type."""
		...
