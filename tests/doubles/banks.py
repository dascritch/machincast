"""Doublure en mémoire du port de la fiche d'une banque (machincast.interface.banks_repository), pour sa suite de contrat
et les scénarios de la fiche (https://github.com/dascritch/machincast/issues/1159).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from machincast.interface.banks_repository import StoredBank
from machincast.plugins.repository import Unreachable


class InMemoryBanks:
	def __init__(self) -> None:
		self.banks: dict[int, StoredBank] = {}
		self.deleted: set[int] = set()
		self.error = ""
		"""Ce que répond une base injoignable ; vide, elle répond."""

	def bank(self, identifier: int) -> StoredBank | None:
		self._reach()
		return self.banks.get(identifier)

	def name_taken(self, name: str, identifier: int | None) -> bool:
		self._reach()
		others = [known for number, known in self.banks.items() if number not in {identifier, *self.deleted}]
		return any(known.name == name for known in others)

	def insert(self, bank: StoredBank) -> int:
		identifier = max(self.banks, default=0) + 1
		self.update(identifier, bank)
		return identifier

	def update(self, identifier: int, bank: StoredBank) -> None:
		self._reach()
		self.banks[identifier] = bank

	def _reach(self) -> None:
		if self.error != "":
			raise Unreachable(self.error)
