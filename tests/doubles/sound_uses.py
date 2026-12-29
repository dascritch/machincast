"""Doublure en mémoire du port de ce qui se sert d'un sonore (machincast.interface.sound_uses_repository), pour sa suite de
contrat et les scénarios de la fiche d'un sonore (https://github.com/dascritch/machincast/issues/1159).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from machincast.interface.sound_uses_repository import Relation, SoundPlay
from machincast.plugins.repository import Unreachable

ORDER = ("sequence", "bank", "event")


class InMemorySoundUses:
	def __init__(self) -> None:
		self.related: dict[int, list[Relation]] = {}
		"""Ce qui cite chaque sonore."""
		self.directories: dict[int, list[str]] = {}
		"""Les répertoires de chaque banque."""
		self.played: dict[int, list[SoundPlay]] = {}
		self.error = ""
		"""Ce que répond une base injoignable ; vide, elle répond."""

	def relations(self, identifier: int) -> list[Relation]:
		self._reach()
		return sorted(
			self.related.get(identifier, []), key=lambda item: (ORDER.index(item.category), item.name, item.identifier)
		)

	def remove(self, identifier: int, category: str, item: int) -> None:
		self._reach()
		self.related[identifier] = [
			known
			for known in self.related.get(identifier, [])
			if (known.category, known.identifier) != (category, item)
		]

	def bank_directories(self, bank: int) -> list[str]:
		self._reach()
		return sorted(self.directories.get(bank, []))

	def plays(self, identifier: int, limit: int) -> list[SoundPlay]:
		self._reach()
		return sorted(self.played.get(identifier, []), key=lambda play: play.start, reverse=True)[:limit]

	def _reach(self) -> None:
		if self.error != "":
			raise Unreachable(self.error)
