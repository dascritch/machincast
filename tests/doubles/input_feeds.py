"""Doublure en mémoire du port des feeds des entrées audio (machincast.interface.input_feeds_repository), pour sa suite de
contrat et ses scénarios (https://github.com/dascritch/machincast/issues/1159).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from collections.abc import Iterator
from contextlib import contextmanager

from machincast.plugins.repository import Unreachable


class InMemoryInputFeeds:
	def __init__(self) -> None:
		self.names: dict[int, str] = {}
		"""Le nom de chaque feed, d'entrée audio ou non."""
		self.devices: dict[str, int] = {}
		"""Le feed de chaque périphérique."""
		self.streams: dict[int, str] = {}
		"""Le titre du stream qui suit chaque feed d'entrée audio."""
		self.error = ""
		"""Ce que répond une base injoignable ; vide, elle répond."""

	def feeds(self) -> dict[str, int]:
		self._reach()
		return dict(self.devices)

	def name_taken(self, name: str, identifier: int | None) -> bool:
		self._reach()
		return any((known == name) and (feed != identifier) for feed, known in self.names.items())

	def insert(self, name: str, device: str) -> None:
		self._reach()
		identifier = max(self.names, default=0) + 1
		self.names[identifier] = name
		self.devices[device] = identifier
		self.streams[identifier] = name

	def change_name(self, identifier: int, name: str) -> None:
		self._reach()
		self.names[identifier] = name

	@contextmanager
	def together(self) -> Iterator[None]:
		self._reach()
		names, devices, streams = dict(self.names), dict(self.devices), dict(self.streams)
		try:
			yield
		except BaseException:
			self.names, self.devices, self.streams = names, devices, streams
			raise

	def _reach(self) -> None:
		if self.error != "":
			raise Unreachable(self.error)
