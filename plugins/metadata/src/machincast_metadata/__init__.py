"""Les métadonnées des émissions et de la radio : liens, textes, adresses e-mail et images, publiées par le push et
dans les calendriers exportés (https://github.com/dascritch/machincast/issues/649).

- Dans Machin interface et Machin player, la réponse au point « grid.event_metadata »
  (machincast_metadata.catalogue) ; dans Machin player, pour les publications du plugin « push ».
- Dans Machin interface, l'encadré « Métadonnées » de la fiche d'un événement (machincast_metadata.section), et la
  fenêtre du plugin, menu « Plugins », qui règle les champs et le répertoire des documents
  (machincast_metadata.settings).
"""

from typing import Any

from machincast.plugins import Plugin
from machincast_metadata.catalogue import Catalogue
from machincast_metadata.metadata_postgres import PostgresMetadata


def register(plugin: Plugin) -> None:
	"""S'abonne aux points du binaire qui le charge ; seul Machin interface importe Qt."""
	open_metadata = plugin.repository(PostgresMetadata)
	catalogue = Catalogue(open_metadata)
	plugin.on("grid.event_metadata", catalogue.answer)
	if plugin.context.executable == "Machin_interface":
		from machincast_metadata import section, settings

		def card_section(data: Any) -> object:
			return section.MetadataSection(data["repository"], data["parent"], catalogue.forget, data.get("card"))

		def window(data: Any) -> object:
			return settings.MetadataSettings(open_metadata, data.get("parent"), catalogue.forget)

		plugin.on("interface.event_card", card_section)
		plugin.on("interface.plugin_window", window)
