"""Le port des feeds des entrées audio (https://github.com/dascritch/machincast/issues/1159,
machincast.interface.input_feeds). L'adaptateur est machincast.interface.input_feeds_postgres, la doublure des tests
tests.doubles.input_feeds. La fiche d'un feed a le sien, machincast.interface.feeds_repository."""

from contextlib import AbstractContextManager
from typing import Protocol


class InputFeedsRepository(Protocol):
	"""Chaque opération lève Unreachable (machincast.plugins.repository) quand la base ne répond pas."""

	def feeds(self) -> dict[str, int]:
		"""Le feed de chaque périphérique qui en a un."""
		...

	def name_taken(self, name: str, identifier: int | None) -> bool:
		"""Un autre feed, d'entrée audio ou non, porte ce nom."""
		...

	def insert(self, name: str, device: str) -> None:
		"""Le feed de ce périphérique, et un stream actif qui le suit, tous deux de ce nom."""
		...

	def change_name(self, identifier: int, name: str) -> None:
		"""Un feed qui porte déjà ce nom ne change pas."""
		...

	def together(self) -> AbstractContextManager[None]:
		"""Ce qui se lit et s'écrit dedans l'est tout ensemble : une erreur annule tout."""
		...
