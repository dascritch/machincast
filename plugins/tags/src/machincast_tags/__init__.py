"""Les étiquettes des sonores : des mots posés à la main, par type, « Ambiance », « Genre » ou « Tempo »
(https://github.com/dascritch/machincast/issues/385).

Leurs tables sont celles du cœur (https://github.com/dascritch/machincast/issues/1095), pour que d'autres fonctions s'en
servent. Le plugin les montre et les change, dans Machin interface :

- l'encart « Étiquettes » de la fiche d'un sonore (machincast_tags.section,
  https://github.com/dascritch/machincast/issues/1096) ;
- les entrées du clic droit sur des sonores choisis (machincast_tags.selection,
  https://github.com/dascritch/machincast/issues/1097) ;
- la fenêtre du plugin, menu « Plugins », où les types et les étiquettes se renomment, se réunissent et se suppriment
  (machincast_tags.management, https://github.com/dascritch/machincast/issues/1098) ;
- le critère de l'entonnoir des tableaux, qui filtre les sonores d'une étiquette, ou sans aucune
  (machincast_tags.criterion, https://github.com/dascritch/machincast/issues/1099, https://github.com/dascritch/machincast/issues/827).

Dans Machin indexer, le genre écrit dans un fichier devient une étiquette, si l'option est cochée dans la fenêtre du plugin
(machincast_tags.file_genres, https://github.com/dascritch/machincast/issues/1100).
"""

from functools import partial

from machincast.plugins import Plugin
from machincast_tags import file_genres
from machincast_tags.file_genres_postgres import PostgresFileGenres
from machincast_tags.sound_tags_postgres import PostgresSoundTags
from machincast_tags.vocabulary_postgres import PostgresVocabulary


def register(plugin: Plugin) -> None:
	"""S'abonne aux points du binaire qui le charge ; seul Machin interface importe Qt."""
	if plugin.context.executable == "Machin_indexer":
		plugin.on("indexer.sound_detailed", partial(file_genres.detailed, plugin.repository(PostgresFileGenres)))
	if plugin.context.executable == "Machin_interface":
		from machincast_tags.criterion import criterion
		from machincast_tags.management import TagManager
		from machincast_tags.section import TagSection
		from machincast_tags.selection import offer

		open_vocabulary = plugin.repository(PostgresVocabulary)
		# Le dernier déclaré est celui que reçoit la fiche d'un sonore.
		open_tags = plugin.repository(PostgresSoundTags)
		plugin.on("interface.sound_card", lambda data: TagSection(data["repository"], data["parent"], data.get("card")))
		plugin.on("interface.context_menu", lambda data: offer(open_tags, data))
		plugin.on("interface.plugin_window", lambda data: TagManager(open_vocabulary, data.get("parent")))
		plugin.on("interface.sound_criteria", lambda _data: criterion(open_tags))
