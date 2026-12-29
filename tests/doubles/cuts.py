"""Doublure en mémoire du port des coupures de l'antenne (machincast.interface.cuts_repository), pour sa suite de contrat et
les scénarios des menus (https://github.com/dascritch/machincast/issues/1159).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from machincast.interface.cuts_repository import Fallback, FeedStream
from machincast.plugins.repository import Unreachable


class InMemoryCuts:
	def __init__(self) -> None:
		self.fallback: list[Fallback] = []
		self.streams: dict[int, list[FeedStream]] = {}
		"""Les streams qui suivent chaque feed."""
		self.error = ""
		"""Ce que répond une base injoignable ; vide, elle répond."""

	def fallback_events(self) -> list[Fallback]:
		self._reach()
		return sorted(self.fallback, key=lambda event: (event.name, event.identifier))

	def feed_stream(self, feed: int) -> FeedStream:
		self._reach()
		streams = sorted(self.streams.get(feed, []), key=lambda stream: (not stream.active, stream.identifier))
		return next(iter(streams), FeedStream())

	def _reach(self) -> None:
		if self.error != "":
			raise Unreachable(self.error)
