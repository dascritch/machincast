"""Les banques colorées : chaque banque a sa couleur dans les tableaux de Machin interface, pour s'y retrouver quand on prend
le direct (https://github.com/dascritch/machincast/issues/1312).

Dans Machin interface, la fiche d'une banque choisit sa couleur (machincast_color_the_banks.section), la fenêtre du plugin,
menu « Plugins », étend les couleurs à la frise de l'onglet Antenne (machincast_color_the_banks.settings), et le point
« interface.bank_colour » les donne (machincast_color_the_banks.palette).
"""

from typing import Any

from machincast.plugins import Plugin
from machincast_color_the_banks.banks_postgres import PostgresColours
from machincast_color_the_banks.palette import Palette


def register(plugin: Plugin) -> None:
	"""S'abonne aux points de Machin interface, seul binaire qui le charge ; ses écrans, qui importent Qt, ne s'importent
	qu'ici."""
	from machincast_color_the_banks.section import ColourSection
	from machincast_color_the_banks.settings import ColoursSettings

	open_colours = plugin.repository(PostgresColours)
	palette = Palette(open_colours)

	def card_section(data: Any) -> object:
		return ColourSection(
			data["repository"], data["card"].ui.form, data["card"].ui.mode, palette.forget, data["parent"]
		)

	plugin.on("interface.bank_colour", palette.answer)
	plugin.on("interface.bank_card", card_section)
	plugin.on("interface.plugin_window", lambda data: ColoursSettings(open_colours, palette.forget, data.get("parent")))
