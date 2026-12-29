"""Le port de la liste d'éléments d'une séquence ou d'un événement
(https://github.com/dascritch/machincast/issues/1159, machincast.interface.items), construit pour l'une ou pour l'autre.
L'adaptateur est machincast.interface.items_postgres, la doublure des tests tests.doubles.items. Ce qu'on y met vient de
machincast.interface.elements_repository."""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class ListItem:
	"""Une ligne de la liste."""

	line: int | None
	"""Son identifiant en base, qu'elle garde d'un enregistrement à l'autre : l'historique de diffusion la désigne. None
	pour une ligne ajoutée."""
	category: str
	element: int


@dataclass(frozen=True)
class ItemPage:
	"""Des lignes qui se suivent."""

	items: list[ListItem]
	after: int | None = None
	"""La position de la dernière, s'il en reste après ; None : tout est lu
	(https://github.com/dascritch/machincast/issues/383)."""
	left: int = 0
	"""Le nombre de lignes qui restent."""
	stream_left: bool = False
	"""Un stream parmi elles."""


class ItemsRepository(Protocol):
	"""Chaque opération lève Unreachable (machincast.plugins.repository) quand la base ne répond pas."""

	def page(self, parent: int, after: int, limit: int | None) -> ItemPage:
		"""Les lignes de la séquence ou de l'événement qui suivent cette position, 0 pour la première ; au plus limit, ou
		toutes."""
		...

	def replace(self, parent: int, items: list[ListItem]) -> None:
		"""La liste devient celle-ci, dans cet ordre : une ligne gardée prend sa nouvelle position, une ligne absente s'en
		va, une ligne ajoutée se crée. Une ligne n'est jamais reprise d'une autre liste."""
		...
