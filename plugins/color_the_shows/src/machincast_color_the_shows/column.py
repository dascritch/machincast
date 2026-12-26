"""La colonne « Genre » de l'onglet Événements (https://github.com/dascritch/machincast/issues/711) : le nom du genre
de chaque événement, vide sans genre, par le point du cœur « interface.list_columns ». Ses valeurs se lisent avec la
liste, dans sa transaction : un genre changé ailleurs se voit à la lecture suivante.
"""

from collections.abc import Mapping
from typing import Any

from machincast.interface.lists import ListColumn
from machincast_color_the_shows.genres_repository import GenresRepository
from machincast_color_the_shows.texts import t


def genre_names(repository: GenresRepository) -> dict[int, str]:
	"""Le nom du genre de chaque événement qui en a un."""
	names = {}
	for identifier, name, _colour in repository.genres():
		names[identifier] = name
	found = {}
	for event, genre in repository.event_genres().items():
		if genre in names:
			found[event] = names[genre]
	return found


def columns(data: Mapping[str, Any]) -> list[ListColumn]:
	"""La colonne « Genre », pour la seule liste des événements."""
	if data.get("category") != "event":
		return []
	return [ListColumn(t("Genre"), genre_names)]
