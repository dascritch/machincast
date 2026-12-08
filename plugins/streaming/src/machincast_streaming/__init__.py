"""La diffusion de l'antenne en stream, vers des relais Icecast (https://github.com/dascritch/machincast/issues/386).

- Dans Machin player, « player.service_start » démarre un fil par destination active, qui capte le port de monitoring
  de la carte de l'antenne, l'encode et l'envoie au relais ; « player.sound_start » donne à chaque flux le texte
  public du sonore qui commence ; « player.service_stop » les arrête (machincast_streaming.streamer).
- Dans Machin interface, la fenêtre du plugin, menu « Plugins », règle les destinations, chacune dans sa fiche
  (machincast_streaming.window, machincast_streaming.card),
  et le point « interface.on_air_outputs » montre les destinations actives sous la carte de l'antenne, dans les
  Paramètres du service.

Les destinations sont des paramètres de la table parameters du cœur (machincast_streaming.destinations), leurs mots de
passe chiffrés par la clé parameters.key de machincast.toml.
"""

from datetime import datetime
from typing import Any

from machincast.configuration import Configuration
from machincast.database import Role, open_connection
from machincast.plugins import Plugin
from machincast_streaming.destinations import Connection, Destination, read_destinations, summary, usable


def _connector(configuration: Configuration, role: Role) -> Any:
	def connect() -> Connection:
		database = configuration.database
		return open_connection(database.socket, database.production, role)

	return connect


def read_usable(connect: Any, key: str | None) -> list[Destination]:
	"""Les destinations à envoyer : actives et bien réglées."""
	with connect() as connection, connection.transaction():
		found = read_destinations(connection, key)
	kept = []
	for destination in found:
		if usable(destination):
			kept.append(destination)
	return kept


def _station(plugin: Plugin) -> Any:
	"""La station de Machin player, sur la base de production, au rôle de la lecture."""
	from machincast.player.saving import record
	from machincast_streaming.streamer import FAILED, Shared, Station

	configuration = plugin.context.configuration
	connect = _connector(configuration, Role.PLAYBACK)
	key = configuration.parameters.key

	def incident(message: str, instant: datetime) -> None:
		with connect() as connection:
			record(connection, "incident", FAILED, message, instant)

	def audio() -> Any:
		return configuration.audio

	shared = Shared(audio, configuration.metadata.public_text, incident, lambda: datetime.now().astimezone())
	return Station(lambda: read_usable(connect, key), shared)


def register(plugin: Plugin) -> None:
	"""S'abonne aux points du binaire qui le charge ; seul Machin interface importe Qt."""
	if plugin.context.executable == "Machin_player":
		station = _station(plugin)
		plugin.on("player.service_start", station.start)
		plugin.on("player.service_stop", station.stop)
		plugin.on("player.sound_start", station.sound_start)
		return
	if plugin.context.executable == "Machin_interface":
		from machincast.interface.sound_cards import ON_AIR_OUTPUTS
		from machincast_streaming import window

		configuration = plugin.context.configuration
		connect = _connector(configuration, Role.INTERFACE)

		def outputs(_data: Any) -> object:
			return on_air_outputs(connect)

		def open_window(data: Any) -> object:
			return window.StreamingWindow(
				connect, configuration.parameters.key, data.get("parent"), configuration.metadata.public_text
			)

		plugin.on(ON_AIR_OUTPUTS, outputs)
		plugin.on("interface.plugin_window", open_window)


def on_air_outputs(connect: Any) -> list[Any]:
	"""Une ligne « Stream » par destination active, sous la carte de l'antenne ; rien sans base."""
	import psycopg

	from machincast.interface.sound_cards import OnAirOutput
	from machincast_streaming.texts import t

	try:
		found = read_usable(connect, None)
	except psycopg.Error:
		return []
	lines = []
	for destination in found:
		lines.append(
			OnAirOutput(
				"Stream", summary(destination), t("Set in the window of the plugin “Streaming”, menu “Plugins”.")
			)
		)
	return lines
