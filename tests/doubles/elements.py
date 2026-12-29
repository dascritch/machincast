"""Doublure en mémoire du port de ce qui peut entrer dans une liste (machincast.interface.elements_repository), pour sa
suite de contrat et les scénarios d'une fiche (https://github.com/dascritch/machincast/issues/1159).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from dataclasses import replace

from machincast.interface.elements_repository import ListedBank, ListedElement, ListedFeed, ListedSequence, ListedSound
from machincast.plugins.repository import Unreachable


class InMemoryElements:
	def __init__(self) -> None:
		self.sounds: list[ListedSound] = []
		self.banks: list[ListedBank] = []
		self.sequences: list[ListedSequence] = []
		self.feeds: dict[int, ListedFeed] = {}
		self.error = ""
		"""Ce que répond une base injoignable ; vide, elle répond."""

	def _of(self, category: str) -> list[ListedElement]:
		return [*{"sound": self.sounds, "bank": self.banks, "sequence": self.sequences}[category]]

	def listed(self, category: str, identifiers: list[int]) -> list[ListedElement]:
		self._reach()
		return [element for element in self._of(category) if element.identifier in identifiers]

	def sounds_per_file(self, files: list[str]) -> list[ListedSound]:
		self._reach()
		return [sound for sound in self.sounds if sound.file in files]

	def existing(self, category: str, identifiers: list[int]) -> set[int]:
		self._reach()
		return {element.identifier for element in self._of(category) if element.identifier is not None} & set(
			identifiers
		)

	def feed(self, feed: int) -> ListedFeed | None:
		self._reach()
		return self.feeds.get(feed)

	def add_stream(self, feed: int, name: str) -> int:
		self._reach()
		identifier = 1000 + len(self.sounds)
		self.sounds.append(ListedSound(identifier, None, name, None, self.feeds[feed].url))
		self.feeds[feed] = replace(self.feeds[feed], stream=identifier)
		return identifier

	def offered(self) -> frozenset[str]:
		self._reach()
		found = {"sound": self.sounds, "bank": self.banks, "sequence": self.sequences, "feed": self.feeds}
		return frozenset(category for category, elements in found.items() if len(elements) > 0)

	def no_repeat_banks(self) -> dict[int, str]:
		self._reach()
		return {bank.identifier: bank.name for bank in self.banks if bank.no_repeat}

	def _reach(self) -> None:
		if self.error != "":
			raise Unreachable(self.error)
