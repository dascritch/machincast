"""Port des genres et des couleurs des émissions (https://github.com/dascritch/machincast/issues/913).

La palette, la section de la fiche, la colonne de l'onglet Événements et la fenêtre du plugin reçoivent un
GenresRepository, jamais une connexion. PostgresGenres (machincast_color_the_shows.genres_postgres) le réalise ; la suite
de contrat (tests/contrat) vérifie aussi la doublure en mémoire, InMemoryGenres.
"""

from collections.abc import Callable
from contextlib import AbstractContextManager
from typing import Protocol


class Unreachable(Exception):
	"""La base ne répond pas, ou refuse une lecture ou un enregistrement."""


class GenresRepository(Protocol):
	"""Les genres, la couleur de chaque priorité, et le genre des événements."""

	def genres(self) -> list[tuple[int, str, str]]:
		"""Les genres, par nom sans tenir compte de la casse : identifiant, nom et couleur."""
		...

	def priorities(self) -> dict[str, str]:
		"""La couleur de chaque priorité qui en a une."""
		...

	def event_genres(self) -> dict[int, int]:
		"""Le genre de chaque événement qui en a un."""
		...

	def event_genre(self, event: int) -> int | None: ...

	def write_genre(self, event: int, genre: int | None) -> None:
		"""Le genre de l'événement, ou aucun, sans toucher à ses autres propriétés."""
		...

	def save(self, kept: list[tuple[int | None, str, str]], priority_colours: dict[str, str]) -> None:
		"""Les genres tels qu'ils sont réglés, identifiant, nom et couleur, un nouveau sans identifiant ; ceux qui manquent
		partent, et les événements qui les avaient perdent leur genre. Puis la couleur de chaque priorité donnée. À
		appeler dans une transaction."""
		...


Opener = Callable[[], AbstractContextManager[GenresRepository]]
"""Ouvre le dépôt sur sa propre connexion, le temps d'une transaction ; lève Unreachable si la base ne suit pas."""
