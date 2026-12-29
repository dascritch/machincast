"""Doublure en mémoire du port des actions sur une sélection (machincast.interface.groups_repository), pour sa suite de
contrat et les scénarios de ces actions (https://github.com/dascritch/machincast/issues/1159).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from machincast.interface.groups_repository import Moved
from machincast.plugins.repository import Unreachable


class InMemoryGroups:
	def __init__(self) -> None:
		self.names: dict[int, str] = {}
		"""Le nom de chaque banque."""
		self.banks: dict[int, list[int]] = {}
		"""Les sonores de chaque banque, dans son ordre."""
		self.streams: set[int] = set()
		"""Les streams : ils n'ont pas d'audit."""
		self.audited: set[int] = set()
		"""Les fichiers dont l'audit complet est demandé."""
		self.hiding: dict[int, bool | None] = {}
		self.error = ""
		"""Ce que répond une base injoignable ; vide, elle répond."""

	def banks_of(self, sounds: list[int]) -> list[int]:
		self._reach()
		found = [bank for bank, held in self.banks.items() if not set(held).isdisjoint(sounds)]
		return sorted(found, key=lambda bank: (self.names[bank], bank))

	def bank_names(self, banks: list[int]) -> list[str]:
		self._reach()
		return [self.names[bank] for bank in banks if bank in self.names]

	def add(self, sounds: list[int], banks: list[int]) -> Moved:
		self._reach()
		new = {}
		for bank in banks:
			new[bank] = [sound for sound in sounds if sound not in self.banks[bank]]
			self.banks[bank] = [*self.banks[bank], *new[bank]]
		return self._moved(new)

	def remove(self, sounds: list[int], banks: list[int]) -> Moved:
		self._reach()
		gone = {}
		for bank in banks:
			gone[bank] = [sound for sound in self.banks[bank] if sound in sounds]
			self.banks[bank] = [sound for sound in self.banks[bank] if sound not in sounds]
		return self._moved(gone)

	def ask_audit(self, sounds: list[int]) -> int:
		self._reach()
		files = set(sounds) - self.streams
		self.audited |= files
		return len(files)

	def ask_bank_audit(self, banks: list[int]) -> int:
		return self.ask_audit([*set().union(*(self.banks[bank] for bank in banks))])

	def hide(self, banks: list[int], *, value: bool | None) -> int:
		self._reach()
		self.hiding |= dict.fromkeys(banks, value)
		return len(banks)

	def _moved(self, changed: dict[int, list[int]]) -> Moved:
		return Moved(
			len(set().union(*changed.values())), len([bank for bank, sounds in changed.items() if sounds != []])
		)

	def _reach(self) -> None:
		if self.error != "":
			raise Unreachable(self.error)
