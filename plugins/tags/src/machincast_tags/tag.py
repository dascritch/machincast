"""Une étiquette, son type, et ce qu'une saisie en propose (https://github.com/dascritch/machincast/issues/1096). Ni Qt, ni
base : un nom se compare sans majuscules, comme en base."""

from collections.abc import Iterable
from dataclasses import dataclass, replace
from typing import Self

from machincast.interface.folding import without_accents


@dataclass(frozen=True)
class Tag:
	name: str
	kind: str
	"""Son type : « Ambiance », « Genre », « Tempo »…"""

	@property
	def proposed(self) -> str:
		"""Ce que montre la saisie, qui cherche dans le nom comme dans le type."""
		return f"{self.name} — {self.kind}"


def in_order(tags: Iterable[Tag]) -> list[Tag]:
	"""Par type, puis par nom."""
	return sorted(tags, key=lambda tag: (without_accents(tag.kind), without_accents(tag.name)))


def cleaned(text: str) -> str:
	"""Un nom saisi, sans espaces autour ni en double."""
	return " ".join(text.split())


@dataclass(frozen=True)
class Vocabulary:
	"""Les types et les étiquettes qui existent."""

	kinds: frozenset[str] = frozenset()
	tags: frozenset[Tag] = frozenset()

	def proposals(self, text: str) -> list[Tag]:
		"""Celles dont le nom ou le type contient ce texte, même sans ses accents."""
		wanted = without_accents(text)
		return in_order(tag for tag in self.tags if wanted in without_accents(tag.proposed))

	def named(self, text: str) -> list[Tag]:
		"""Celles qui portent ce nom, chacune d'un type, ou celle que dit une proposition entière."""
		return in_order(tag for tag in self.tags if text.lower() in {tag.name.lower(), tag.proposed.lower()})

	def tag(self, name: str, kind: str) -> Tag:
		"""L'étiquette de ce nom et de ce type : celle qui existe, ou une nouvelle, sous le nom du type qui existe."""
		wanted = Tag(name, next((known for known in self.kinds if known.lower() == kind.lower()), kind))
		same = [tag for tag in self.named(name) if tag.kind == wanted.kind]
		return next(iter(same), wanted)

	def including(self, tag: Tag) -> Self:
		"""Avec cette étiquette et son type, s'ils n'y sont pas."""
		return replace(self, kinds=self.kinds | {tag.kind}, tags=self.tags | {tag})
