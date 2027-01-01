"""Le port des vues enregistrées (https://github.com/dascritch/machincast/issues/827) : ce qu'un tableau montre, sous un
nom, pour toute la station (machincast.interface.saved_views). L'adaptateur est machincast.interface.saved_views_postgres,
la doublure des tests tests.doubles.saved_views."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from machincast.interface.filters import Filter


@dataclass(frozen=True)
class SavedView:
	"""Les filtres, le texte tapé et le tri d'un tableau. Ni sa période, ni ses colonnes, propres à chaque compte."""

	table: str
	"""« airplay », « simulation », « search », « incidents », ou le genre d'une liste, « sound »."""
	name: str = ""
	filters: tuple[Filter, ...] = ()
	text: str = ""
	sorted_by: str = ""
	"""Le titre de la colonne qui le trie ; vide, son ordre d'avant tout clic."""
	descending: bool = False
	key: str = ""
	"""Ce qui la désigne en base, même renommée ; vide, elle n'y est pas encore."""


class SavedViewsRepository(Protocol):
	"""Chaque opération lève Unreachable (machincast.plugins.repository) quand la base ne répond pas."""

	def views(self, table: str) -> Sequence[SavedView]:
		"""Celles de ce tableau, par nom, sans tenir compte des majuscules ni des accents."""
		...

	def save(self, view: SavedView) -> None:
		"""Ajoute la vue, ou remplace celle qui a la même clé : la renommer, c'est l'enregistrer sous un autre nom."""
		...

	def delete(self, view: SavedView) -> None:
		"""Sans effet sur une vue déjà supprimée d'un autre poste."""
		...
