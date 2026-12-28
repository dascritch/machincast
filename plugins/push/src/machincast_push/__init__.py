"""Le plugin « push » : les informations de l'antenne, poussées vers les partenaires de la station, à chaque changement
d'événement ou de titre (https://github.com/dascritch/machincast/issues/123), en HTTP ou par un implant PHP
(https://github.com/dascritch/machincast/issues/665).

- Dans Machin cast (https://github.com/dascritch/machincast/issues/1124), les points « cast.event_start » et
  « cast.sound_start » font rendre les documents de chaque publication active, puis les envoyer à chacune de ses
  destinations, dans son propre fil (machincast_push.pushing) ; après « cast.air_stop », plus de nouvelle tentative. Les
  publications de la grille se rendent au début de l'antenne (« cast.air_start »), au retour de Machin player
  (« cast.air_back »), à chaque relecture de la grille (« cast.grid_reread ») et chaque heure
  (https://github.com/dascritch/machincast/issues/303).
- Dans Machin interface, la fenêtre du plugin, menu « Plugins » (machincast_push.window) : les publications et les
  destinations, leurs réglages, les secrets des destinations, les templates des documents, et les essais. Le menu
  signale les destinations dont l'implant PHP est à regénérer (« interface.plugin_notice », notice,
  https://github.com/dascritch/machincast/issues/781).

Destinations et publications sont des paramètres de la table parameters du cœur (machincast_push.model), les secrets des
destinations chiffrés par la clé parameters.key de machincast.toml (machincast.shared.parameters).
"""

from datetime import datetime
from typing import Any

from machincast.clock import SystemClock
from machincast.plugins import Plugin
from machincast.plugins.repository import Opener, Unreachable
from machincast_push import antenna, model
from machincast_push.push_postgres import PostgresPush
from machincast_push.push_repository import AirRepository, PushRepository
from machincast_push.pushing import FAILED, Incidents, Pusher, incident_message
from machincast_push.texts import t


def cast_pusher(plugin: Plugin, open_push: Opener[PushRepository]) -> Pusher:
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
		grid=read_grid,
		weeks=read_weeks,
	)


def notice(open_push: Opener[PushRepository]) -> str:
	"""Ce que le plugin signale dans le menu « Plugins » : les destinations dont l'implant PHP est à regénérer, par leur
	nom ; rien sans elles, ni sans base. Leurs secrets ne sont pas lus
	(https://github.com/dascritch/machincast/issues/781)."""
	try:
		with open_push() as repository:
			destinations = repository.destinations(None)
	except Unreachable:
		return ""
	names = []
	for destination in model.outdated_destinations(destinations.values()):
		names.append(destination.display())
	if names == []:
		return ""
	return t("PHP implant to generate again: {destinations}").format(destinations=", ".join(names))


def register(plugin: Plugin) -> None:
	"""S'abonne aux points du binaire qui le charge ; seul Machin interface importe Qt."""
	open_push = plugin.repository(PostgresPush)
	if plugin.context.executable == "Machin_cast":
		pusher = cast_pusher(plugin, open_push)
		plugin.on("cast.air_start", pusher.start)
		plugin.on("cast.air_back", pusher.announce_grid)
		plugin.on("cast.air_stop", pusher.close)
		plugin.on("cast.event_start", pusher.announce)
		plugin.on("cast.sound_start", pusher.announce)
		plugin.on("cast.grid_reread", pusher.announce_grid)
		return
	if plugin.context.executable == "Machin_interface":
		from machincast_push import window

		configuration = plugin.context.configuration

		def open_window(data: Any) -> object:
			return window.PushWindow(configuration, open_push, data.get("parent"))

		plugin.on("interface.plugin_window", open_window)
		plugin.on("interface.plugin_notice", lambda data: notice(open_push))
