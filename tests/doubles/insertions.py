"""Doublure en mémoire du port du sous-menu « Insérer après ce sonore » (machincast.interface.insertions_repository), pour
sa suite de contrat et les scénarios du menu (https://github.com/dascritch/machincast/issues/1159).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from machincast.interface.insertions_repository import Named
from machincast.plugins.repository import Unreachable


class InMemoryInsertions:
	def __init__(self) -> None:
		self.stored_sequences: list[Named] = []
		self.stored_banks: list[Named] = []
		self.error = ""
		"""Ce que répond une base injoignable ; vide, elle répond."""

	def sequences(self) -> list[Named]:
		return self._by_name(self.stored_sequences)

	def banks(self) -> list[Named]:
		return self._by_name(self.stored_banks)

	def _by_name(self, stored: list[Named]) -> list[Named]:
		if self.error != "":
			raise Unreachable(self.error)
		return sorted(stored, key=lambda named: (named.name.lower(), named.identifier))
