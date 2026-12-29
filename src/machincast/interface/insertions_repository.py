"""Le port du sous-menu « Insérer après ce sonore » (https://github.com/dascritch/machincast/issues/1159,
machincast.interface.interruption.OnAirMenu). L'adaptateur est machincast.interface.insertions_postgres, la doublure des
tests tests.doubles.insertions."""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class Named:
	"""Une séquence ou une banque, telle que le menu la propose."""

	identifier: int
	name: str


class InsertionsRepository(Protocol):
	"""Les éléments non supprimés, par nom. Chaque opération lève Unreachable (machincast.plugins.repository) quand la base ne
	répond pas."""

	def sequences(self) -> list[Named]: ...

	def banks(self) -> list[Named]: ...
