"""Doublure en mémoire du port des vues enregistrées (machincast.interface.saved_views_repository), pour sa suite de
contrat et les scénarios des écrans (https://github.com/dascritch/machincast/issues/827).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from dataclasses import replace
from itertools import count

from machincast.interface.folding import without_accents
from machincast.interface.saved_views_repository import SavedView
from machincast.plugins.repository import Unreachable


class InMemorySavedViews:
	def __init__(self) -> None:
		self.stored: dict[str, SavedView] = {}
		self.keys = map(str, count(1))
		self.error = ""
		"""Ce que répond une base injoignable ; vide, elle répond."""

	def views(self, table: str) -> list[SavedView]:
		self._reach()
		found = [view for view in self.stored.values() if view.table == table]
		return sorted(found, key=lambda view: (without_accents(view.name), view.key))

	def save(self, view: SavedView) -> None:
		self._reach()
		key = (view.key) or (next(self.keys))
		self.stored[key] = replace(view, key=key)

	def delete(self, view: SavedView) -> None:
		self._reach()
		self.stored.pop(view.key, None)

	def _reach(self) -> None:
		if self.error != "":
			raise Unreachable(self.error)
