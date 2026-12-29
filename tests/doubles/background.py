"""Doublure en mémoire du port du fil musical garanti (machincast.interface.background_repository), pour sa suite de
contrat et ses scénarios (https://github.com/dascritch/machincast/issues/1159).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from collections.abc import Iterator
from contextlib import contextmanager

from machincast.plugins.repository import Unreachable


class InMemoryBackground:
	def __init__(self) -> None:
		self.names: list[str] = []
		"""Les noms internes des événements qui ne sont pas supprimés."""
		self.backgrounds: dict[str, str] = {}
		"""Les fils musicaux, parmi eux, avec le nom canonique qu'ils remplacent."""
		self.error = ""
		"""Ce que répond une base injoignable ; vide, elle répond."""

	def exists(self) -> bool:
		self._reach()
		return self.backgrounds != {}

	def names_like(self, name: str) -> set[str]:
		self._reach()
		return {known for known in self.names if f"{known} ".startswith(f"{name} ")}

	def insert(self, name: str, created_for: str) -> None:
		self._reach()
		self.names.append(name)
		self.backgrounds[name] = created_for

	@contextmanager
	def together(self) -> Iterator[None]:
		self._reach()
		names, backgrounds = list(self.names), dict(self.backgrounds)
		try:
			yield
		except BaseException:
			self.names, self.backgrounds = names, backgrounds
			raise

	def _reach(self) -> None:
		if self.error != "":
			raise Unreachable(self.error)
