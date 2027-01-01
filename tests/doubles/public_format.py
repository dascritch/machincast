"""Doublure en mémoire du port du format général du titrage public (machincast.interface.public_format_repository), pour
sa suite de contrat et les scénarios des fiches (https://github.com/dascritch/machincast/issues/170).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from machincast.plugins.repository import Unreachable


class InMemoryPublicFormat:
	def __init__(self) -> None:
		self.text = ""
		self.error = ""
		"""Ce que répond une base injoignable ; vide, elle répond."""

	def sounds_format(self) -> str:
		self._reach()
		return self.text

	def keep_sounds_format(self, text: str) -> None:
		self._reach()
		self.text = text

	def _reach(self) -> None:
		if self.error != "":
			raise Unreachable(self.error)
