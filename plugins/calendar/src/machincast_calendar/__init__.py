"""Le plugin « calendrier » : le planning des semaines à venir, exporté depuis Machin interface pour l'imprimer, par
semaine ou par jour, en PDF, HTML ou CSV (https://github.com/dascritch/machincast/issues/662).

Dans Machin interface, la fenêtre du plugin, menu « Plugins » (machincast_calendar.window), au point
« interface.plugin_window » ; le planning se lit dans la grille (machincast_calendar.planning), avec ce qu'y font les
plugins : l'émission d'un créneau en alternance, la session que rejoue une rediffusion, la couleur des émissions.
"""

from typing import Any

from machincast.configuration import Configuration
from machincast.database import Role, open_connection
from machincast.plugins import Plugin
from machincast_calendar.planning import Connection


def _connector(configuration: Configuration) -> Any:
	def connect() -> Connection:
		database = configuration.database
		return open_connection(database.socket, database.production, Role.INTERFACE)

	return connect


def register(plugin: Plugin) -> None:
	"""S'abonne aux points du binaire qui le charge : seul Machin interface, qui importe Qt."""
	if plugin.context.executable != "Machin_interface":
		return
	from machincast_calendar import window

	configuration = plugin.context.configuration

	def open_window(data: Any) -> object:
		return window.CalendarWindow(configuration, _connector(configuration), data.get("parent"))

	plugin.on("interface.plugin_window", open_window)
