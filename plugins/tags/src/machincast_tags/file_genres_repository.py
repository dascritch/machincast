"""Port du genre des fichiers posé en étiquette (https://github.com/dascritch/machincast/issues/1100).

Machin indexer l'ouvre pour chaque fichier lu (machincast_tags.file_genres). PostgresFileGenres
(machincast_tags.file_genres_postgres) le réalise ; la suite de contrat (tests/contrat) vérifie aussi la doublure en
mémoire, InMemoryVocabulary.
"""

from typing import Protocol


class FileGenresRepository(Protocol):
	def taken(self, sound: int) -> str | None:
		"""Le genre déjà repris du fichier de ce sonore ; None, aucun."""
		...

	def take(self, sound: int, genre: str) -> None:
		"""Pose l'étiquette de ce genre, retire celle du genre déjà repris, si le sonore la porte encore, et retient ce
		genre. Rien si aucun type ne reçoit le genre des fichiers (VocabularyRepository.tag_file_genres).

		D'un type qui n'accepte qu'une étiquette par sonore, celle choisie à la main reste."""
		...
