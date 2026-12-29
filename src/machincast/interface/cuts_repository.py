"""Le port des coupures de l'antenne, par un secours ou par un feed (https://github.com/dascritch/machincast/issues/1159,
machincast.interface.interruption). L'adaptateur est machincast.interface.cuts_postgres, la doublure des tests
tests.doubles.cuts."""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class Fallback:
	"""Un événement de secours, que l'interface propose pour couper l'antenne."""

	identifier: int
	name: str


@dataclass(frozen=True)
class FeedStream:
	"""Le stream qui suit un feed ; sans identifiant, aucun ne le suit."""

	identifier: int | None = None
	active: bool = False


class CutsRepository(Protocol):
	"""Chaque opération lève Unreachable (machincast.plugins.repository) quand la base ne répond pas."""

	def fallback_events(self) -> list[Fallback]:
		"""Les événements de secours, non supprimés, par nom."""
		...

	def feed_stream(self, feed: int) -> FeedStream:
		"""Le stream non supprimé qui suit ce feed : un actif d'abord, puis le plus ancien."""
		...
