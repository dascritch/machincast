"""Doublure en mémoire du port du station ID régulier (machincast_timely_station_id.station_repository), pour tester la
case de la fiche et la fenêtre du plugin sans PostgreSQL (https://github.com/dascritch/machincast/issues/921)."""

from collections.abc import Iterator
from contextlib import contextmanager

from machincast_timely_station_id.station_repository import StationRepository

from machincast.plugins.repository import Unreachable


class InMemoryStation:
	"""Des banques, et les événements cochés, d'abord aucun."""

	def __init__(self) -> None:
		self._regular: set[int] = set()
		self._banks: list[str] = []

	def add_bank(self, name: str) -> None:
		self._banks.append(name)

	def regular(self, event: int) -> bool:
		return event in self._regular

	def write_regular(self, event: int, *, regular: bool) -> None:
		self._regular.discard(event)
		if regular:
			self._regular.add(event)

	def bank_names(self) -> list[str]:
		return sorted(self._banks, key=str.lower)

	@contextmanager
	def opened(self) -> Iterator[StationRepository]:
		"""Le dépôt, comme l'ouvre le cœur (machincast.plugins.repository)."""
		yield self


@contextmanager
def unreachable() -> Iterator[StationRepository]:
	"""Une base qui ne répond pas."""
	raise Unreachable("connexion refusée")
	yield
