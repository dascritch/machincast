"""Doublure en mémoire des ports des étiquettes (machincast_tags.sound_tags_repository), celui d'un sonore et celui de
plusieurs à la fois, pour leur suite de contrat et les scénarios sans PostgreSQL (https://github.com/dascritch/machincast/issues/1096, https://github.com/dascritch/machincast/issues/1097)."""

from collections import Counter
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from typing import Self

from machincast_tags.tag import Tag, in_order

from machincast.interface.folding import without_accents
from machincast.plugins.repository import Unreachable


class InMemorySoundTags:
	"""Les types, les étiquettes, et celles de chaque sonore ; un nom se compare sans majuscules, comme en base."""

	def __init__(self) -> None:
		self._kinds: dict[str, str] = {}
		self._tags: dict[tuple[str, str], Tag] = {}
		self._sounds: dict[int, list[Tag]] = {}
		self.error = ""
		"""Ce que répond une base injoignable ; vide, elle répond."""

	def keep(self, tag: Tag) -> Tag:
		"""L'étiquette telle qu'elle est gardée : celle qui existe, ou la nouvelle, avec son type."""
		kind = self._kinds.setdefault(tag.kind.lower(), tag.kind)
		return self._tags.setdefault((kind.lower(), tag.name.lower()), Tag(tag.name, kind))

	def add_kind(self, name: str) -> None:
		self._kinds.setdefault(name.lower(), name)

	def kinds(self) -> list[str]:
		return sorted(self._kinds.values(), key=without_accents)

	def tags(self) -> list[Tag]:
		return in_order(self._tags.values())

	def tags_of(self, sound: int) -> list[Tag]:
		return in_order(self._sounds.get(sound, []))

	def write(self, sound: int, tags: Sequence[Tag]) -> None:
		self._sounds[sound] = list(dict.fromkeys(self.keep(tag) for tag in tags))

	def carried(self, sounds: Sequence[int]) -> list[tuple[Tag, int]]:
		counts = Counter(tag for sound in sounds for tag in self.tags_of(sound))
		return [(tag, counts[tag]) for tag in in_order(counts)]

	def add(self, sounds: Sequence[int], tag: Tag) -> int:
		kept = self.keep(tag)
		changed = [sound for sound in sounds if kept not in self.tags_of(sound)]
		for sound in changed:
			self._sounds[sound] = [*self.tags_of(sound), kept]
		return len(changed)

	def remove(self, sounds: Sequence[int], tag: Tag) -> int:
		changed = [sound for sound in sounds if tag in self.tags_of(sound)]
		for sound in changed:
			self._sounds[sound].remove(tag)
		return len(changed)

	@contextmanager
	def opened(self) -> Iterator[Self]:
		"""Le dépôt, comme l'ouvre le cœur (machincast.plugins.repository)."""
		if self.error != "":
			raise Unreachable(self.error)
		yield self
