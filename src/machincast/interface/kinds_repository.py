"""Le port des genres d'éléments que l'interface montre (https://github.com/dascritch/machincast/issues/1159,
machincast.interface.kinds). L'adaptateur est machincast.interface.kinds_postgres, la doublure tests.doubles.kinds."""

from typing import NamedTuple, Protocol


class Counts(NamedTuple):
	"""Combien d'éléments de chaque genre, sans les supprimés."""

	events: int
	sequences: int
	banks: int


class KindsRepository(Protocol):
	def counts(self) -> Counts:
		"""Lève Unreachable (machincast.plugins.repository) quand la base ne répond pas."""
		...
