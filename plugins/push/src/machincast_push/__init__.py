"""Le plugin « push » : les informations de l'antenne, poussées vers les partenaires de la station, à chaque changement
d'événement ou de titre (https://github.com/dascritch/machincast/issues/123), par le mode
d'envoi de chaque destination : HTTP, ou celui d'un autre plugin
(https://github.com/dascritch/machincast/issues/1138).

- Dans Machin cast (https://github.com/dascritch/machincast/issues/1124), les points « cast.event_start » et
  « cast.sound_start » font rendre les documents de chaque publication active, puis les envoyer à chacune de ses
  destinations, dans son propre fil (machincast_push.pushing) ; après « cast.air_stop », plus de nouvelle tentative. Les
  publications de la grille se rendent au début de l'antenne (« cast.air_start »), au retour de Machin player
  (« cast.air_back »), à chaque relecture de la grille (« cast.grid_reread ») et chaque heure
  (https://github.com/dascritch/machincast/issues/303). Les essais et les renvois que commande la fenêtre s'y font aussi
  (« cast.order », machincast_push.orders, https://github.com/dascritch/machincast/issues/1153). Les publications
  d'incidents, et leur bilan quotidien, suivent le log, que l'antenne tourne ou non, de « cast.start » à « cast.stop »
  (machincast_push.log_watch, https://github.com/dascritch/machincast/issues/687, https://github.com/dascritch/machincast/issues/688).
- Dans Machin interface, la fenêtre du plugin, menu « Plugins » (machincast_push.window) : les publications et les
  destinations, leurs réglages, les secrets des destinations, les templates des documents, et l'aperçu ; elle n'envoie
  rien. Le menu
  signale ce qu'un mode d'envoi demande de faire pour ses destinations, ou celles dont le plugin du mode n'est pas activé
  (« interface.plugin_notice », notice).

Il déclare le point « push.transports », demandé à chaque usage des modes d'envoi : le plugin répond un
machincast_push.transport.Transport (https://github.com/dascritch/machincast/issues/1138).

Destinations et publications sont des paramètres de la table parameters du cœur (machincast_push.model), les secrets des
destinations chiffrés par la clé parameters.key de machincast.toml (machincast.shared.parameters).
"""

import functools
from datetime import datetime
from typing import Any

from machincast.clock import SystemClock
from machincast.plugins import Plugin
from machincast.plugins.repository import Opener, Unreachable
from machincast.shared import cast_orders
from machincast_push import alerts, antenna
from machincast_push.log_watch import LogWatch
from machincast_push.orders import Orders
from machincast_push.push_postgres import PostgresPush
from machincast_push.push_repository import AirRepository, PushRepository
from machincast_push.pushing import FAILED, Incidents, Pusher, incident_message
from machincast_push.transport import POINT
from machincast_push.transports import Transports


def cast_pusher(plugin: Plugin, open_push: Opener[PushRepository], transports: Transports) -> Pusher:
	"""Le Pusher de Machin cast, sur la base de production, à son rôle."""
	configuration = plugin.context.configuration
	clock = SystemClock()

	def write_incident(channel: str, reason: str, instant: datetime) -> None:
		with open_push() as repository:
			repository.note_incident(FAILED, incident_message(channel, reason), instant)

	def read_antenna(repository: AirRepository) -> antenna.Antenna:
		return antenna.build(repository, plugin.context.playing, configuration.metadata, clock.now())

	def read_grid(repository: AirRepository, days: int) -> tuple[antenna.Show, ...]:
		return antenna.grid_shows(repository, clock.now(), days)

	def read_weeks(repository: AirRepository, days: int) -> tuple[antenna.Show, ...]:
		return antenna.week_shows(repository, clock.now(), days)

	return Pusher(
		open_push=open_push,
		antenna=read_antenna,
		key=configuration.parameters.key,
		clock=clock,
		incidents=Incidents(write_incident),
		attempt=transports.attempt,
		is_message=transports.is_message,
		grid=read_grid,
		weeks=read_weeks,
	)


def notice(open_push: Opener[PushRepository], transports: Transports) -> str:
	"""Ce que les modes d'envoi signalent de leurs destinations dans le menu « Plugins » ; rien sans base. Leurs secrets ne
	sont pas lus (https://github.com/dascritch/machincast/issues/781)."""
	try:
		with open_push() as repository:
			destinations = repository.destinations()
	except Unreachable:
		return ""
	return "; ".join(transports.notices(destinations.values()))


def register(plugin: Plugin) -> None:
	"""S'abonne aux points du binaire qui le charge ; seul Machin interface importe Qt."""
	open_push = plugin.repository(PostgresPush)
	plugin.declare(
		POINT, "asked at each use of the sending modes, without data: the plugin answers a machincast_push Transport"
	)
	transports = Transports(plugin.points)
	if plugin.context.executable == "Machin_cast":
		pusher = cast_pusher(plugin, open_push, transports)
		watch = LogWatch(pusher, plugin.context.configuration.schedule.daily)
		plugin.on("cast.start", watch.start)
		plugin.on("cast.stop", watch.stop)
		plugin.on("cast.air_start", pusher.start)
		plugin.on("cast.air_back", pusher.announce_grid)
		plugin.on("cast.air_stop", pusher.close)
		plugin.on("cast.event_start", pusher.announce)
		plugin.on("cast.sound_start", pusher.announce)
		plugin.on("cast.grid_reread", pusher.announce_grid)
		plugin.on("cast.order", Orders(pusher, transports).follow)
		return
	if plugin.context.executable == "Machin_interface":
		from machincast_push import window

		configuration = plugin.context.configuration
		ask = functools.partial(cast_orders.ask, configuration.player.state_socket, plugin.manifest.name)

		def open_window(data: Any) -> window.PushWindow:
			return window.PushWindow(configuration, open_push, transports, ask, data.get("parent"))

		def launched(data: Any) -> None:
			"""Qui a demandé à Machin prepare d'être prévenu donne les adresses au lancement de l'interface
			(https://github.com/dascritch/machincast/issues/395)."""
			if alerts.awaited(plugin.context.settings, open_push):
				window.alone(open_window(data), data.get("parent")).open()

		plugin.on("interface.launched", launched)
		plugin.on("interface.plugin_window", open_window)
		plugin.on("interface.plugin_notice", lambda data: notice(open_push, transports))
