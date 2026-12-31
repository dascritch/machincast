"""Doublure en mémoire du port des étiquettes d'un sonore (machincast_tags.sound_tags_repository), pour sa suite de contrat
et les scénarios de l'encart sans PostgreSQL (https://github.com/dascritch/machincast/issues/1096)."""

from collections.abc import Sequence

from machincast_tags.tag import Tag, in_order

from machincast.interface.folding import without_accents


class InMemorySoundTags:
	"""Les types, les étiquettes, et celles de chaque sonore ; un nom se compare sans majuscules, comme en base."""

	def __init__(self) -> None:
		self._kinds: dict[str, str] = {}
		self._tags: dict[tuple[str, str], Tag] = {}
		self._sounds: dict[int, list[Tag]] = {}

	def add(self, tag: Tag) -> Tag:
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
		self._sounds[sound] = list(dict.fromkeys(self.add(tag) for tag in tags))
