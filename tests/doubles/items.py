"""Doublure en mémoire du port de la liste d'éléments d'une séquence ou d'un événement
(machincast.interface.items_repository), pour sa suite de contrat et les scénarios d'une fiche
(https://github.com/dascritch/machincast/issues/1159).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

import itertools
from collections.abc import Collection
from dataclasses import replace

from machincast.interface.items_repository import ItemPage, ListItem
from machincast.plugins.repository import Unreachable


class InMemoryItems:
	def __init__(self, streams: Collection[int] = ()) -> None:
		self.lists: dict[int, list[ListItem]] = {}
		"""Les lignes de chaque séquence, ou de chaque événement, dans leur ordre."""
		self.streams = streams
		"""Les sonores qui sont des streams."""
		self.numbers = itertools.count(1)
		self.error = ""
		"""Ce que répond une base injoignable ; vide, elle répond."""

	def page(self, parent: int, after: int, limit: int | None) -> ItemPage:
		self._reach()
		rest = self.lists.get(parent, [])[after:]
		if (limit is None) or (len(rest) <= limit):
			return ItemPage(rest)
		left = rest[limit:]
		stream_left = any((item.category == "sound") and (item.element in self.streams) for item in left)
		return ItemPage(rest[:limit], after + limit, len(left), stream_left)

	def replace(self, parent: int, items: list[ListItem]) -> None:
		self._reach()
		own = {item.line for item in self.lists.get(parent, [])}
		kept = [item for item in items if (item.line is None) or (item.line in own)]
		self.lists[parent] = [self._numbered(item) for item in kept]

	def _numbered(self, item: ListItem) -> ListItem:
		if item.line is not None:
			return item
		return replace(item, line=next(self.numbers))

	def _reach(self) -> None:
		if self.error != "":
			raise Unreachable(self.error)
