"""La diffusion de l'antenne en stream, vers des relais Icecast (https://github.com/dascritch/machincast/issues/386).

- Dans Machin cast (https://github.com/dascritch/machincast/issues/1123), « cast.air_start » démarre un fil par destination
  active, qui capte le port de monitoring de la carte de l'antenne, l'encode et l'envoie au relais ; « cast.sound_start »
  donne à chaque flux le texte public du sonore qui commence ; « cast.air_back » relance aussitôt ceux qui ne partent
  plus, au retour de Machin player ; « cast.air_stop » les arrête (machincast_streaming.streamer). Les tests que commande
  la fiche d'une destination s'y font aussi (« cast.order », machincast_streaming.orders,
  https://github.com/dascritch/machincast/issues/1157).
- Dans Machin interface, la fenêtre du plugin, menu « Plugins », règle les destinations, chacune dans sa fiche
  (machincast_streaming.window, machincast_streaming.card),
  et le point « interface.on_air_outputs » montre les destinations actives sous la carte de l'antenne, dans les
  Paramètres du service. Le point « interface.banners » donne le bandeau des échecs de connexion, et des
  reconnexions, de chaque destination qui l'alerte (machincast_streaming.states,
  https://github.com/dascritch/machincast/issues/822).

Les destinations sont des paramètres de la table parameters du cœur (machincast_streaming.destinations), leurs mots de
passe chiffrés par la clé parameters.key de machincast.toml.
"""

import functools
from datetime import datetime
from typing import Any

from machincast.plugins import Plugin
from machincast.plugins.repository import Opener, Unreachable
from machincast.shared import cast_orders
from machincast.shared.protocol import player_pb2 as contract
from machincast_streaming.destinations import Destination, summary, usable
from machincast_streaming.states import message
from machincast_streaming.streams_postgres import PostgresStreams
from machincast_streaming.streams_repository import StreamsRepository


def read_usable(open_streams: Opener[StreamsRepository], key: str | None) -> list[Destination]:
	"""Les destinations à envoyer : actives et bien réglées."""
	with open_streams() as repository:
		return [destination for destination in repository.destinations(key) if usable(destination)]


def _station(plugin: Plugin, open_streams: Opener[StreamsRepository]) -> Any:
	"""La station de Machin cast, sur la base de production, au rôle de Machin cast."""
	from machincast_streaming.streamer import FAILED, Shared, Station

	configuration = plugin.context.configuration
	key = configuration.parameters.key

	def incident(message: str, instant: datetime) -> None:
		with open_streams() as repository:
			repository.note_incident(FAILED, message, instant)

	def audio() -> Any:
		return configuration.audio

	def publish(state: Any) -> None:
		with open_streams() as repository:
			repository.write_state(state)

	def on_air() -> bool:
		playing = plugin.context.playing
		return (playing is not None) and (playing.status != contract.STATUS_STOPPED)

	shared = Shared(
		audio,
		configuration.metadata.public_text,
		incident,
		lambda: datetime.now().astimezone(),
		publish=publish,
		on_air=on_air,
	)
	return Station(lambda: read_usable(open_streams, key), shared)


def register(plugin: Plugin) -> None:
	"""S'abonne aux points du binaire qui le charge ; seul Machin interface importe Qt."""
	open_streams = plugin.repository(PostgresStreams)
	if plugin.context.executable == "Machin_cast":
		# Les ordres chargent GStreamer, dont le serveur intranet se passe.
		from machincast_streaming.orders import Orders

		station = _station(plugin, open_streams)
		plugin.on("cast.air_start", station.start)
		plugin.on("cast.air_back", station.resume)
		plugin.on("cast.air_stop", station.stop)
		plugin.on("cast.sound_start", station.sound_start)
		configuration = plugin.context.configuration
		orders = Orders(open_streams, configuration.parameters.key, configuration.metadata.public_text)
		plugin.on("cast.order", orders.follow)
		return
	if plugin.context.executable == "Machin_interface":
		from machincast.interface.plugin_banners import BANNERS
		from machincast.interface.sound_cards import ON_AIR_OUTPUTS
		from machincast_streaming import window
		from machincast_streaming.card import DestinationCard

		configuration = plugin.context.configuration
		ask = functools.partial(cast_orders.ask, configuration.player.state_socket, plugin.manifest.name)

		def outputs(_data: Any) -> object:
			return on_air_outputs(open_streams)

		def banners(_data: Any) -> object:
			return stream_banners(open_streams)

		def open_window(data: Any) -> object:
			return window.StreamingWindow(
				open_streams, configuration.parameters.key, ask, data.get("parent"), configuration.metadata.public_text
			)

		def launched(data: Any) -> None:
			"""Sans aucune destination, la fiche d'une nouvelle s'ouvre au lancement de l'interface
			(https://github.com/dascritch/machincast/issues/372)."""
			with open_streams() as repository:
				found = repository.destinations(None)
			if found == []:
				DestinationCard(
					open_streams,
					configuration.parameters.key,
					ask,
					None,
					set(),
					configuration.metadata.public_text,
					data.get("parent"),
				).open()

		plugin.on("interface.launched", launched)
		plugin.on(ON_AIR_OUTPUTS, outputs)
		plugin.on(BANNERS, banners)
		plugin.on("interface.plugin_window", open_window)


def stream_banners(open_streams: Opener[StreamsRepository]) -> list[str]:
	"""Les messages du bandeau de l'interface : un par flux en échec ou en reconnexion, dont la destination alerte ;
	rien sans base, ni pour l'état d'un Machin cast qui ne tourne plus."""
	now = datetime.now().astimezone()
	try:
		with open_streams() as repository:
			found = repository.states()
	except Unreachable:
		return []
	lines = []
	for name in sorted(found):
		state = found[name]
		said = message(state, now)
		if (state.fresh(now)) and (said is not None):
			lines.append(said)
	return lines


def on_air_outputs(open_streams: Opener[StreamsRepository]) -> list[Any]:
	"""Une ligne « Stream » par destination active, sous la carte de l'antenne ; rien sans base."""
	from machincast.interface.sound_cards import OnAirOutput
	from machincast_streaming.texts import t

	try:
		found = read_usable(open_streams, None)
	except Unreachable:
		return []
	lines = []
	for destination in found:
		lines.append(
			OnAirOutput(
				"Stream", summary(destination), t("Set in the window of the plugin “Streaming”, menu “Plugins”.")
			)
		)
	return lines
