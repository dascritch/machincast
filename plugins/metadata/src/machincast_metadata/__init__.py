"""Les métadonnées des émissions et de la radio : liens, textes, adresses e-mail et images, publiées par le push et
dans les calendriers exportés (https://github.com/dascritch/machincast/issues/649).

- Dans Machin interface et Machin player, la réponse au point « grid.event_metadata »
  (machincast_metadata.catalogue) ; dans Machin player, pour les publications du plugin « push ».
- Dans Machin interface, l'encadré « Métadonnées » de la fiche d'un événement (machincast_metadata.section), et la
  fenêtre du plugin, menu « Plugins », qui règle les champs et le répertoire des documents
  (machincast_metadata.settings).
"""

from typing import Any

from machincast.database import Role, open_connection
from machincast.plugins import Plugin
from machincast_metadata import queries
from machincast_metadata.catalogue import Catalogue

ROLES = {"Machin_interface": Role.INTERFACE, "Machin_player": Role.PLAYBACK}


def register(plugin: Plugin) -> None:
	"""S'abonne aux points du binaire qui le charge ; seul Machin interface importe Qt."""
	role = ROLES.get(plugin.context.executable)
	if role is None:
		return
	configuration = plugin.context.configuration

	def connect() -> queries.Connection:
		settings = configuration.database
		return open_connection(settings.socket, settings.production, role)

	catalogue = Catalogue(connect)
	plugin.on("grid.event_metadata", catalogue.answer)
	if plugin.context.executable == "Machin_interface":
		from machincast_metadata import section, settings

		def card_section(data: Any) -> object:
			return section.MetadataSection(data["connection"], data["parent"], catalogue.forget, data.get("card"))

		def window(data: Any) -> object:
			return settings.MetadataSettings(configuration, data.get("parent"), saved=catalogue.forget)

		plugin.on("interface.event_card", card_section)
		plugin.on("interface.plugin_window", window)
