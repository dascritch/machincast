"""Doublure en mémoire du port des genres d'éléments (machincast.interface.kinds_repository), pour sa suite de contrat et
les écrans qui s'en servent (https://github.com/dascritch/machincast/issues/1159).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from machincast.interface.kinds_repository import Counts
from machincast.plugins.repository import Unreachable


class InMemoryKinds:
	def __init__(self) -> None:
		self.counted = Counts(0, 0, 0)
		self.error = ""
		"""Ce que répond une base injoignable ; vide, elle répond."""

	def counts(self) -> Counts:
		self.reach()
		return self.counted

	def reach(self) -> None:
		if self.error != "":
			raise Unreachable(self.error)
