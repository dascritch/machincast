"""Le plugin « push » : les informations de l'antenne, poussées vers les partenaires de la station, à chaque changement
d'événement ou de titre (https://github.com/dascritch/machincast/issues/123), en HTTP ou par un implant PHP
(https://github.com/dascritch/machincast/issues/665).

- Dans Machin player, les points « player.event_start » et « player.sound_start » font rendre les documents de chaque
  publication active, puis les envoyer à chacune de ses destinations, dans son propre fil (machincast_push.pushing) ;
  « player.service_stop » arrête les fils. Les publications de la grille se rendent au démarrage (« player.service_start »),
  à chaque demande de relire la grille (« player.grid_reread ») et chaque heure
  (https://github.com/dascritch/machincast/issues/303).
- Dans Machin interface, la fenêtre du plugin, menu « Plugins » (machincast_push.window) : les publications et les
  destinations, leurs réglages, les secrets des destinations, les templates des documents, et les essais. Le menu
  signale les destinations dont l'implant PHP est à regénérer (« interface.plugin_notice », notice,
  https://github.com/dascritch/machincast/issues/781).

Destinations et publications sont des paramètres de la table parameters du cœur (machincast_push.model), les secrets des
destinations chiffrés par la clé parameters.key de machincast.toml (machincast.shared.parameters).
"""

from collections.abc import Callable
from typing import Any

import psycopg

from machincast.clock import SystemClock
from machincast.configuration import Configuration
from machincast.database import Role, open_connection
from machincast.player.saving import record
from machincast.plugins import Plugin
from machincast_push import antenna, model
from machincast_push.pushing import FAILED, Connection, Incidents, Pusher, incident_message
from machincast_push.texts import t


def _connector(configuration: Configuration, role: Role) -> Any:
	def connect() -> Connection:
		database = configuration.database
		return open_connection(database.socket, database.production, role)

	return connect


def player_pusher(plugin: Plugin) -> Pusher:
	"""Le Pusher de Machin player, sur la base de production, au rôle de la lecture."""
	configuration = plugin.context.configuration
	connect = _connector(configuration, Role.PLAYBACK)
	clock = SystemClock()

	def write_incident(channel: str, reason: str, instant: Any) -> None:
		with connect() as connection:
			record(connection, "incident", FAILED, incident_message(channel, reason), instant)

	def read_antenna(connection: Connection) -> antenna.Antenna:
		return antenna.build(connection, plugin.context.playing, configuration.metadata, clock.now())

	def read_grid(connection: Connection, days: int) -> tuple[antenna.Show, ...]:
		return antenna.grid_shows(connection, clock.now(), days)

	def read_weeks(connection: Connection, days: int) -> tuple[antenna.Show, ...]:
		return antenna.week_shows(connection, clock.now(), days)

	return Pusher(
		connect=connect,
		antenna=read_antenna,
		key=configuration.parameters.key,
		clock=clock,
		incidents=Incidents(write_incident),
		grid=read_grid,
		weeks=read_weeks,
	)


def notice(connect: Callable[[], Connection]) -> str:
	"""Ce que le plugin signale dans le menu « Plugins » : les destinations dont l'implant PHP est à regénérer, par leur
	nom ; rien sans elles, ni sans base. Leurs secrets ne sont pas lus
	(https://github.com/dascritch/machincast/issues/781)."""
	try:
		with connect() as connection, connection.transaction():
			destinations = model.read_destinations(connection, None)
	except psycopg.Error:
		return ""
	names = []
	for destination in model.outdated_destinations(destinations.values()):
		names.append(destination.display())
	if names == []:
		return ""
	return t("PHP implant to generate again: {destinations}").format(destinations=", ".join(names))


def register(plugin: Plugin) -> None:
	"""S'abonne aux points du binaire qui le charge ; seul Machin interface importe Qt."""
	if plugin.context.executable == "Machin_player":
		pusher = player_pusher(plugin)
		plugin.on("player.event_start", pusher.announce)
		plugin.on("player.sound_start", pusher.announce)
		plugin.on("player.service_stop", pusher.close)
		plugin.on("player.service_start", pusher.start_grid_clock)
		plugin.on("player.grid_reread", pusher.announce_grid)
		return
	if plugin.context.executable == "Machin_interface":
		from machincast_push import window

		configuration = plugin.context.configuration

		def open_window(data: Any) -> object:
			return window.PushWindow(configuration, _connector(configuration, Role.INTERFACE), data.get("parent"))

		plugin.on("interface.plugin_window", open_window)
		plugin.on("interface.plugin_notice", lambda data: notice(_connector(configuration, Role.INTERFACE)))
