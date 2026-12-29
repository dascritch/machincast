"""Le port commun aux fiches (https://github.com/dascritch/machincast/issues/1159, machincast.interface.card), construit pour
un genre d'élément. L'adaptateur est machincast.interface.card_postgres, la doublure des tests tests.doubles.card. La
suppression a le sien, machincast.interface.deletion_repository."""

from contextlib import AbstractContextManager
from typing import Protocol


class CardRepository(Protocol):
	"""Chaque opération lève Unreachable (machincast.plugins.repository) quand la base ne répond pas."""

	def exists(self, identifier: int) -> bool:
		"""L'élément est en base, même supprimé."""
		...

	def name_taken(self, name: str) -> bool:
		"""Un élément de ce genre, non supprimé, porte ce nom interne."""
		...

	def row(self, identifier: int) -> dict[str, object]:
		"""La ligne de l'élément, en JSON, pour les plugins (https://github.com/dascritch/machincast/issues/591)."""
		...

	def sounds_of_files(self, files: list[str]) -> dict[str, int]:
		"""Le sonore non supprimé de chacun de ces fichiers, sauf ceux qui ne sont pas en base."""
		...

	def add_sounds(self, files: list[str]) -> dict[str, int]:
		"""Ces fichiers entrent en base à l'état aperçu ; leurs sonores."""
		...

	def together(self) -> AbstractContextManager[None]:
		"""Ce qui se lit et s'écrit dedans l'est tout ensemble : une erreur annule tout. Le dépôt d'un plugin, construit
		sur la même connexion, en fait partie."""
		...
