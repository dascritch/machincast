"""Ce que filtre chaque cellule d'une recherche (https://github.com/dascritch/machincast/issues/827) : celles de l'onglet
Recherche et des listes, par la colonne qui les trie."""

from collections.abc import Callable, Mapping
from dataclasses import replace
from typing import Any

from PySide6.QtCore import QModelIndex

from machincast.interface.filters import Filter, directory
from machincast.interface.found_table import FoundTable
from machincast.interface.search_repository import Column, Found


def _sound(found: Found) -> list[Filter]:
	"""L'onglet Recherche réunit l'artiste et le titre d'un sonore dans une seule cellule."""
	return {"sound": [Filter("artist", found.artist), Filter("title", found.title)]}.get(found.category, [])


CELLS: Mapping[Column | int, Callable[[Any], list[Filter]]] = {
	Column.NAME: _sound,
	Column.ARTIST: lambda found: [Filter("artist", found.artist)],
	Column.TITLE: lambda found: [Filter("title", found.title)],
	Column.ADDRESS: lambda found: directory(found.address),
	Column.PUBLIC_NAME: lambda _found: [Filter("public_name", "")],
	Column.CATEGORY: lambda found: [Filter("category", found.category)],
	Column.TYPE: lambda found: [Filter("type", found.sound_type)],
	Column.STATE: lambda found: [Filter("state", found.state)],
	Column.MODE: lambda found: [Filter("mode", found.mode)],
	Column.PRIORITY: lambda found: [Filter("priority", found.priority)],
}
CODED = ("category", "type", "state", "mode", "priority")
"""Les colonnes dont la base garde un code : le filtre se lit par le texte de la cellule."""


def cell_filters(model: FoundTable, index: QModelIndex) -> list[Filter]:
	"""Ce que filtrerait cette cellule ; rien hors d'une ligne."""
	if not index.isValid():
		return []
	found = model.rows[index.row()].found
	offered = CELLS.get(model.layout.sorts[index.column()], lambda _found: [])(found)
	return [_told(filter_, str(index.data())) for filter_ in offered]


def _told(filter_: Filter, text: str) -> Filter:
	if filter_.column in CODED:
		return replace(filter_, label=text)
	return filter_
