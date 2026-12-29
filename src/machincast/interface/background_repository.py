"""Le port du fil musical garanti (https://github.com/dascritch/machincast/issues/1159,
machincast.interface.background_programming). L'adaptateur est machincast.interface.background_postgres, la doublure des
tests tests.doubles.background."""

from contextlib import AbstractContextManager
from typing import Protocol


class BackgroundRepository(Protocol):
	"""Chaque opération lève Unreachable (machincast.plugins.repository) quand la base ne répond pas."""

	def exists(self) -> bool:
		"""Un fil musical, non supprimé, est en base."""
		...

	def names_like(self, name: str) -> set[str]:
		"""Les noms des événements non supprimés qui sont ce nom, ou ce nom suivi d'une espace et d'autre chose."""
		...

	def insert(self, name: str, created_for: str) -> None:
		"""Un fil musical permanent et vide, à ce nom, marqué du nom canonique, en anglais, qu'il remplace
		(https://github.com/dascritch/machincast/issues/825)."""
		...

	def together(self) -> AbstractContextManager[None]:
		"""Ce qui se lit et s'écrit dedans l'est tout ensemble : une erreur annule tout."""
		...
