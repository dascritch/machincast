"""Les couleurs des émissions : chaque événement prend la couleur de son genre, talk, jazz, metal, reggae…, ou celle de
sa priorité, dans le calendrier de Machin interface, celui de Machin webserver et les tableaux d'airplay
(https://github.com/dascritch/machincast/issues/628).

- Dans Machin interface, Machin webserver et Machin player, la réponse au point « grid.event_colour »
  (machincast_color_the_shows.palette, https://github.com/dascritch/machincast/issues/635) ; dans Machin player, pour
  la grille que publie le plugin « push » (https://github.com/dascritch/machincast/issues/303), en lecture seule.
- Dans Machin interface, la section « Genre » de la fiche d'un événement (machincast_color_the_shows.section), la
  colonne « Genre » de l'onglet Événements (machincast_color_the_shows.column,
  https://github.com/dascritch/machincast/issues/711), et la fenêtre du plugin, menu « Plugins », qui règle les genres
  et les couleurs (machincast_color_the_shows.settings).
"""

from typing import Any

from machincast.plugins import Plugin
from machincast_color_the_shows.genres_postgres import ROLES, PostgresGenres, opener
from machincast_color_the_shows.palette import Palette


def register(plugin: Plugin) -> None:
	"""S'abonne aux points du binaire qui le charge ; seul Machin interface importe Qt."""
	executable = plugin.context.executable
	if executable not in ROLES:
		return
	open_genres = opener(plugin.context.configuration.database, executable)
	palette = Palette(open_genres)
	plugin.on("grid.event_colour", palette.answer)
	if executable == "Machin_interface":
		from machincast_color_the_shows import column, section, settings

		def card_section(data: Any) -> object:
			return section.GenreSection(data["repository"], data["parent"], palette.forget, data.get("card"))

		def window(data: Any) -> object:
			return settings.ColoursSettings(open_genres, data.get("parent"), palette.forget)

		plugin.repository(PostgresGenres)
		plugin.on("interface.event_card", card_section)
		plugin.on("interface.list_columns", column.columns)
		plugin.on("interface.plugin_window", window)
