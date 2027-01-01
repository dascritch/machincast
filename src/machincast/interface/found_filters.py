"""Ce que filtre chaque cellule d'une recherche (https://github.com/dascritch/machincast/issues/827) : celles de l'onglet
Recherche et des listes, par la colonne qui les trie."""

from collections.abc import Callable, Mapping
from typing import Any

from PySide6.QtCore import QModelIndex

from machincast.interface.filters import Filter, directory
from machincast.interface.found_table import FoundTable
from machincast.interface.search_repository import Column, Found


def _sound(found: Found, _text: str) -> list[Filter]:
	"""L'onglet Recherche réunit l'artiste et le titre d'un sonore dans une seule cellule."""
	return {"sound": [Filter("artist", found.artist), Filter("title", found.title)]}.get(found.category, [])


CELLS: Mapping[Column | int, Callable[[Any, str], list[Filter]]] = {
	Column.NAME: _sound,
	Column.ARTIST: lambda found, _text: [Filter("artist", found.artist)],
	Column.TITLE: lambda found, _text: [Filter("title", found.title)],
	Column.ADDRESS: lambda found, _text: directory(found.address),
	Column.PUBLIC_NAME: lambda _found, _text: [Filter("public_name", "")],
	Column.CATEGORY: lambda found, text: [Filter("category", found.category, label=text)],
	Column.TYPE: lambda found, text: [Filter("type", found.sound_type, label=text)],
	Column.STATE: lambda found, text: [Filter("state", found.state, label=text)],
	Column.MODE: lambda found, text: [Filter("mode", found.mode, label=text)],
	Column.PRIORITY: lambda found, text: [Filter("priority", found.priority, label=text)],
}
"""Par l'élément de la ligne et le texte de la cellule : là où la base garde un code, le filtre se lit par ce texte."""


def cell_filters(model: FoundTable, index: QModelIndex) -> list[Filter]:
	"""Ce que filtrerait cette cellule."""
	read: Callable[[Any, str], list[Filter]] = CELLS.get(model.layout.sorts[index.column()], lambda _found, _text: [])
	return read(model.rows[index.row()].found, str(index.data()))
