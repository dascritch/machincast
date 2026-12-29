"""Ce que reçoit la liste d'éléments d'une séquence ou d'un événement
(https://github.com/dascritch/machincast/issues/1159, machincast.interface.items)."""

from dataclasses import dataclass

from machincast.interface.elements_repository import ElementsRepository
from machincast.interface.items_repository import ItemsRepository


@dataclass(frozen=True)
class ListPorts:
	items: ItemsRepository
	elements: ElementsRepository
