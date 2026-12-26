"""Les rediffusions : un événement qui rejoue la session précédente d'une émission ou d'un spécial, quelques jours
plus tard, ses mêmes sonores ou sa liste (https://github.com/dascritch/machincast/issues/664).

- Dans chaque binaire qui lit la grille, Machin player, Machin cast, Machin interface et Machin webserver, la session que rejoue
  chaque occurrence d'une rediffusion (machincast_rerun.replay, point « grid.substitutions ») : l'antenne, le
  calendrier, l'intranet et l'affichage public la jouent et la montrent sous le nom de l'émission rediffusée.
- Dans Machin interface, la fiche d'une émission ou d'un spécial règle ses rediffusions, celle d'une rediffusion fixe
  ses réglages et mène à sa source (machincast_rerun.section) ; l'onglet Événements les montre
  (machincast_rerun.notes).
"""

from typing import Any

from machincast.plugins import Plugin
from machincast_rerun import replay
from machincast_rerun.reruns_postgres import PostgresReruns


def register(plugin: Plugin) -> None:
	"""S'abonne aux points du binaire qui le charge ; seul Machin interface importe Qt."""
	plugin.on("grid.substitutions", lambda data: replay.substitution())
	if plugin.context.executable == "Machin_interface":
		from machincast_rerun import notes, section

		plugin.repository(PostgresReruns)

		def card_section(data: Any) -> object:
			return section.RerunSection(data["repository"], data["card"].clock, data["parent"], data["card"])

		plugin.on("interface.event_card", card_section)
		plugin.on("interface.events_list", lambda data: notes.notes(data["repository"]))
