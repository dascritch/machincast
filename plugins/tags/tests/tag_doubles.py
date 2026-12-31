"""Doublures en mémoire des ports des étiquettes : ceux d'un sonore et de plusieurs à la fois
(machincast_tags.sound_tags_repository), et celui des types et des étiquettes (machincast_tags.vocabulary_repository,
https://github.com/dascritch/machincast/issues/1098), pour leurs suites de contrat et les scénarios sans PostgreSQL (https://github.com/dascritch/machincast/issues/1096, https://github.com/dascritch/machincast/issues/1097)."""

from collections import Counter
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from typing import Self

from machincast_tags.tag import Kind, Tag, Vocabulary, in_order
from machincast_tags.vocabulary_repository import GENRE, KindRefusal, KindUse, NameTaken, SeveralTags

from machincast.interface.folding import without_accents
from machincast.plugins.repository import Unreachable
from machincast.shared.result import Err, Ok, Result


class InMemorySoundTags:
	"""Les types, les étiquettes, et celles de chaque sonore ; un nom se compare sans majuscules, comme en base."""

	def __init__(self) -> None:
		self._kinds: dict[str, Kind] = {}
		self._tags: dict[tuple[str, str], Tag] = {}
		self._last = 0
		"""Le dernier identifiant donné à une étiquette."""
		self._sounds: dict[int, list[Tag]] = {}
		self.error = ""
		"""Ce que répond une base injoignable ; vide, elle répond."""

	def keep(self, tag: Tag) -> Tag:
		"""L'étiquette telle qu'elle est gardée : celle qui existe, ou la nouvelle, avec son type."""
		kind = self._kinds.setdefault(tag.kind.lower(), Kind(tag.kind))
		self._last += 1
		return self._tags.setdefault((kind.name.lower(), tag.name.lower()), Tag(tag.name, kind.name, self._last))

	def add_kind(self, kind: Kind) -> None:
		"""Un type, ou ses nouvelles règles."""
		self._kinds[kind.name.lower()] = kind

	def kinds(self) -> list[Kind]:
		return sorted(self._kinds.values(), key=lambda kind: without_accents(kind.name))

	def _free(self, tag: Tag) -> bool:
		return self._kinds.get(tag.kind.lower(), Kind(tag.kind)).owner == ""

	def _placed(self, sound: int, tags: Sequence[Tag]) -> list[Tag]:
		"""Celles d'un sonore, une fois celles-ci posées, dans l'ordre : la dernière d'un type qui n'en accepte qu'une."""
		found = self.tags_of(sound)
		for tag in tags:
			if self._free(tag):
				found = Vocabulary(frozenset(self._kinds.values())).beside(found, self.keep(tag))
		return found

	def tags(self) -> list[Tag]:
		return in_order(self._tags.values())

	def tags_of(self, sound: int) -> list[Tag]:
		return in_order(self._sounds.get(sound, []))

	def write(self, sound: int, tags: Sequence[Tag]) -> None:
		self._sounds[sound] = [tag for tag in self.tags_of(sound) if not self._free(tag)]
		self._sounds[sound] = self._placed(sound, tags)

	def carried(self, sounds: Sequence[int]) -> list[tuple[Tag, int]]:
		counts = Counter(tag for sound in sounds for tag in self.tags_of(sound) if self._free(tag))
		return [(tag, counts[tag]) for tag in in_order(counts)]

	def add(self, sounds: Sequence[int], tag: Tag) -> int:
		if not self._free(tag):
			return 0
		kept = self.keep(tag)
		changed = [sound for sound in sounds if kept not in self.tags_of(sound)]
		for sound in changed:
			self._sounds[sound] = self._placed(sound, [kept])
		return len(changed)

	def remove(self, sounds: Sequence[int], tag: Tag) -> int:
		changed = [sound for sound in sounds if (self._free(tag)) and (tag in self.tags_of(sound))]
		for sound in changed:
			self._sounds[sound].remove(tag)
		return len(changed)

	@contextmanager
	def opened(self) -> Iterator[Self]:
		"""Le dépôt, comme l'ouvre le cœur (machincast.plugins.repository)."""
		if self.error != "":
			raise Unreachable(self.error)
		yield self


class InMemoryVocabulary(InMemorySoundTags):
	"""Les mêmes, avec de quoi les gérer, et y prendre le genre des fichiers (https://github.com/dascritch/machincast/issues/1100)."""

	def __init__(self) -> None:
		super().__init__()
		self._followed: Kind | None = None
		"""Le type qui reçoit le genre des fichiers."""
		self._taken: dict[int, str] = {}

	def vocabulary(self) -> list[KindUse]:
		uses = []
		for kind in self.kinds():
			counted = [(tag, self._carriers(tag)) for tag in self.tags() if tag.kind == kind.name]
			uses.append(KindUse(kind, tuple(counted)))
		return uses

	def _carriers(self, tag: Tag) -> int:
		return sum(tag in tags for tags in self._sounds.values())

	def save_kind(self, name: str, kind: Kind) -> Result[None, KindRefusal]:
		known = self._kinds[name.lower()]
		if (kind.name.lower() != name.lower()) and (kind.name.lower() in self._kinds):
			return Err(NameTaken())
		several = [tags for tags in self._sounds.values() if len([tag for tag in tags if tag.kind == known.name]) > 1]
		if (kind.single) and (several != []):
			return Err(SeveralTags(len(several)))
		if known.owner == "":
			del self._kinds[name.lower()]
			self._kinds[kind.name.lower()] = Kind(kind.name, kind.single)
			if self.file_genres_kind() == known.name:
				self._followed = kind
			for tag in self.tags():
				if tag.kind == known.name:
					self._replace(tag, Tag(tag.name, kind.name, tag.identifier))
		return Ok(None)

	def rename(self, tag: Tag, name: str) -> None:
		if self._free(tag):
			self._replace(tag, Tag(name, tag.kind, self._tags[tag.kind.lower(), tag.name.lower()].identifier))

	def merge(self, tag: Tag, into: Tag) -> None:
		if self._free(tag):
			self._replace(tag, self._tags[into.kind.lower(), into.name.lower()])

	def _replace(self, tag: Tag, new: Tag) -> None:
		self.delete(tag, instead=[new])
		self._tags[new.kind.lower(), new.name.lower()] = new

	def delete(self, tag: Tag, instead: Sequence[Tag] = ()) -> None:
		if self._kinds.get(tag.kind.lower(), Kind("")).owner == "":
			del self._tags[tag.kind.lower(), tag.name.lower()]
			for sound, tags in self._sounds.items():
				if tag in tags:
					self._sounds[sound] = in_order({*(known for known in tags if known != tag), *instead})

	def delete_kind(self, name: str) -> None:
		if (self._kinds[name.lower()].owner == "") and (all(tag.kind.lower() != name.lower() for tag in self.tags())):
			if self.file_genres_kind().lower() == name.lower():
				self._followed = None
			del self._kinds[name.lower()]

	def file_genres_kind(self) -> str:
		if self._followed is None:
			return ""
		return self._followed.name

	def tag_file_genres(self, *, on: bool) -> None:
		self._followed = None
		if (on) and (self._free(Tag("", GENRE))):
			self._followed = self._kinds.setdefault(GENRE.lower(), Kind(GENRE))

	def taken(self, sound: int) -> str | None:
		return self._taken.get(sound)

	def take(self, sound: int, genre: str) -> None:
		kind = self._kinds.get(self.file_genres_kind().lower())
		if (kind is None) or (kind.owner != ""):
			return
		previous = self._tags.get((kind.name.lower(), self._taken.get(sound, "").lower()))
		if previous is not None:
			self.remove([sound], previous)
		self._taken[sound] = genre
		new = self.keep(Tag(genre, kind.name))
		if (not kind.single) or (kind.name not in [tag.kind for tag in self.tags_of(sound)]):
			self.add([sound], new)
