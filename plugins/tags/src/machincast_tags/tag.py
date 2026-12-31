"""Une étiquette, son type, et ce qu'une saisie en propose (https://github.com/dascritch/machincast/issues/1096). Ni Qt, ni
base : un nom se compare sans majuscules, comme en base."""

from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from typing import Self

from machincast.interface.folding import without_accents


@dataclass(frozen=True)
class Tag:
	name: str
	kind: str
	"""Son type : « Ambiance », « Genre », « Tempo »…"""
	identifier: int | None = field(default=None, compare=False)
	"""Celui de la base, pour la recherche (https://github.com/dascritch/machincast/issues/1099) ; None, pas encore créée."""

	@property
	def proposed(self) -> str:
		"""Ce que montre la saisie, qui cherche dans le nom comme dans le type."""
		return f"{self.name} — {self.kind}"


@dataclass(frozen=True)
class Kind:
	"""Un type d'étiquettes, et ses règles (https://github.com/dascritch/machincast/issues/1098)."""

	name: str
	single: bool = False
	"""Un sonore ne porte qu'une étiquette de ce type."""
	owner: str = ""
	"""Le plugin qui seul change ce type et ses étiquettes ; vide, chacun le peut."""


def in_order(tags: Iterable[Tag]) -> list[Tag]:
	"""Par type, puis par nom."""
	return sorted(tags, key=lambda tag: (without_accents(tag.kind), without_accents(tag.name)))


def cleaned(text: str) -> str:
	"""Un nom saisi, sans espaces autour ni en double."""
	return " ".join(text.split())


@dataclass(frozen=True)
class Vocabulary:
	"""Les types et les étiquettes qui existent."""

	kinds: frozenset[Kind] = frozenset()
	tags: frozenset[Tag] = frozenset()

	def kind(self, name: str) -> Kind:
		"""Le type de ce nom : celui qui existe, ou un nouveau."""
		return next((known for known in self.kinds if known.name.lower() == name.lower()), Kind(name))

	def free(self) -> list[Tag]:
		"""Les étiquettes que chacun pose et retire."""
		return in_order(tag for tag in self.tags if self.kind(tag.kind).owner == "")

	def proposals(self, text: str) -> list[Tag]:
		"""Celles dont le nom ou le type contient ce texte, même sans ses accents."""
		wanted = without_accents(text)
		return [tag for tag in self.free() if wanted in without_accents(tag.proposed)]

	def named(self, text: str) -> list[Tag]:
		"""Celles qui portent ce nom, chacune d'un type, ou celle que dit une proposition entière."""
		return [tag for tag in self.free() if text.lower() in {tag.name.lower(), tag.proposed.lower()}]

	def tag(self, name: str, kind: str) -> Tag:
		"""L'étiquette de ce nom et de ce type : celle qui existe, ou une nouvelle, sous le nom du type qui existe."""
		wanted = Tag(name, self.kind(kind).name)
		same = [tag for tag in self.named(name) if tag.kind == wanted.kind]
		return next(iter(same), wanted)

	def including(self, tag: Tag) -> Self:
		"""Avec cette étiquette et son type, s'ils n'y sont pas."""
		return replace(self, kinds=self.kinds | {self.kind(tag.kind)}, tags=self.tags | {tag})

	def beside(self, tags: Iterable[Tag], tag: Tag) -> list[Tag]:
		"""Celles d'un sonore, une fois cette étiquette posée : elle remplace celle d'un type qui n'en accepte qu'une."""
		replaced = {True: tag.kind, False: None}[self.kind(tag.kind).single]
		return in_order({*(known for known in tags if known.kind != replaced), tag})
