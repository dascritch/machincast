"""Le port de ce qui peut entrer dans la liste d'une séquence ou d'un événement
(https://github.com/dascritch/machincast/issues/1159, machincast.interface.items). L'adaptateur est
machincast.interface.elements_postgres, la doublure des tests tests.doubles.elements."""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class ListedSound:
	"""Ce que montre la ligne d'un sonore."""

	identifier: int | None
	"""None pour un fichier déposé, pas encore en base."""
	artist: str | None
	title: str | None
	file: str | None
	address: str | None
	"""Le fichier, ou l'adresse du stream."""


@dataclass(frozen=True)
class ListedBank:
	"""Ce que montre la ligne d'une banque."""

	identifier: int
	name: str
	mode: str
	no_repeat: bool


@dataclass(frozen=True)
class ListedSequence:
	"""Ce que montre la ligne d'une séquence."""

	identifier: int
	name: str
	count: int
	first_bank: int | None
	"""La banque de sa première ligne ; None si ce n'en est pas une."""
	last_bank: int | None


type ListedElement = ListedSound | ListedBank | ListedSequence


@dataclass(frozen=True)
class ListedFeed:
	name: str
	url: str
	stream: int | None
	"""Le premier stream, par titre, qui suit le feed ; None s'il n'y en a pas."""


class ElementsRepository(Protocol):
	"""Chaque opération lève Unreachable (machincast.plugins.repository) quand la base ne répond pas."""

	def listed(self, category: str, identifiers: list[int]) -> list[ListedElement]:
		"""Ceux de ces éléments d'un genre qui sont en base, dans un ordre quelconque."""
		...

	def sounds_per_file(self, files: list[str]) -> list[ListedSound]:
		"""Les sonores de ces fichiers qui sont en base."""
		...

	def existing(self, category: str, identifiers: list[int]) -> set[int]:
		"""Ceux de ces éléments d'un genre qui sont en base, sans rien en lire : une liste peut en avoir des milliers."""
		...

	def feed(self, feed: int) -> ListedFeed | None: ...

	def add_stream(self, feed: int, name: str) -> int:
		"""Un stream actif, de ce nom, qui suit le feed ; son identifiant."""
		...

	def offered(self) -> frozenset[str]:
		"""Les genres dont il y a de quoi ajouter à une liste, « feed » compris
		(https://github.com/dascritch/machincast/issues/737)."""
		...

	def no_repeat_banks(self) -> dict[int, str]:
		"""Les banques « ne pas répéter », par identifiant, avec leur nom."""
		...
