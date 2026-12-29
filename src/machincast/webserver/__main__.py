"""Machin_webserver : le serveur intranet et son API (https://github.com/dascritch/machincast/issues/538).

Éteint par défaut : il refuse de démarrer tant que intranet.enabled n'est pas vrai, ce que règle la page « Intranet »
des paramètres du service, et sans le plugin « api » (https://github.com/dascritch/machincast/issues/999) ; ses pages,
elles, demandent aussi « web_space ».

Avec --service, l'option de son unité systemd, il n'ouvre aucun port : il ne répond qu'à nginx, qui a le réseau, le HTTPS
et le certificat (machincast.webserver.nginx), par une socket Unix. Lancé autrement, à la main, par l'interface ou Machin
demo, il ne répond qu'au poste lui-même, en HTTP (https://github.com/dascritch/machincast/issues/1183).

Il s'arrête proprement sur SIGTERM ou SIGINT. Tant qu'il sert, son PID est noté dans son répertoire d'état
(machincast.webserver.process), où l'interface le retrouve pour l'arrêter. Avec --keep-open, pour le terminal que
lance l'interface sans le service (https://github.com/dascritch/machincast/issues/544), un arrêt sur une erreur garde
la fenêtre ouverte sur sa raison.
"""

import argparse
import asyncio
import dataclasses
import logging
import signal
from collections.abc import Collection, Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import psycopg
from hypercorn.asyncio import serve
from hypercorn.config import Config
from hypercorn.middleware import ProxyFixMiddleware
from psycopg.rows import TupleRow

from machincast import plugins
from machincast.cli import launch
from machincast.configuration import Configuration, Intranet
from machincast.database import Role, open_connection
from machincast.i18n import _
from machincast.maintenance import stay_open
from machincast.service import INTRANET_UNIT_FILE, web_socket
from machincast.shared.grid_postgres import PostgresGrid
from machincast.shared.grid_repository import GridRepository
from machincast.webserver import network, process, rendering
from machincast.webserver.antenna_postgres import PostgresAntenna
from machincast.webserver.api import ApiV1
from machincast.webserver.app import Intranet as Application
from machincast.webserver.catalogue_postgres import PostgresCatalogue
from machincast.webserver.extensions import POINT, Extensions
from machincast.webserver.pages import Pages
from machincast.webserver.portal import Portal
from machincast.webserver.process import DISABLED_CODE, WEB_SPACE
from machincast.webserver.sessions_postgres import PostgresSessions

log = logging.getLogger(__name__)

EXECUTABLE = "Machin_webserver"
DESCRIPTION = _("Serves the intranet and its API of MachinCast, when it is switched on.")
STOPPED_ON_ERROR = _("Machin webserver stopped on an error: this window stays open, close it whenever you want.")


def _hypercorn(bound: list[str]) -> Config:
	"""En clair : nginx a le TLS, et sans lui rien ne sort du poste."""
	config = Config()
	config.bind = bound
	config.accesslog = None
	config.errorlog = logging.getLogger("machincast.webserver.server")
	config.server_names = []
	config.include_server_header = False
	return config


def behind_nginx(socket: Path) -> Config:
	"""Sur une socket Unix, que seuls ouvrent ce compte et son groupe, celui de nginx
	(https://github.com/dascritch/machincast/issues/1183) : aucun port."""
	config = _hypercorn([f"unix:{socket}"])
	config.umask = 0o007
	return config


def on_this_computer(port: int) -> Config:
	"""En HTTP, sur les seules adresses du poste pour lui-même (https://github.com/dascritch/machincast/issues/1183)."""
	return _hypercorn(network.loopbacks(port))


def trusting_nginx(application: Application) -> ProxyFixMiddleware:
	"""L'adresse, l'hôte et le protocole d'une requête sont ceux que donne nginx. Seulement derrière sa socket : un autre
	client pourrait les inventer."""
	return ProxyFixMiddleware(application)  # type: ignore[arg-type]


def guarded(settings: Intranet, *, production: bool) -> Intranet:
	"""Les réglages de l'intranet, sans « aucune validation » de la première connexion en production, le serveur
	installé en service : elle se valide alors au pupitre, avec un code
	(https://github.com/dascritch/machincast/issues/600)."""
	if (production) and (settings.first_login == "none"):
		log.error(
			_(
				"the first login without validation is impossible in production: it is validated at the desk, with a "
				"code"
			)
		)
		return dataclasses.replace(settings, first_login="desk_code")
	return settings


def application(configuration: Configuration, offered: Collection[str]) -> Application:
	"""L'application de l'intranet, sur la base de production, au rôle machincast_webserver. offered : les fonctions
	qu'activent les plugins chargés ; elles seules ouvrent ses pages (https://github.com/dascritch/machincast/issues/999)."""
	database = configuration.database

	def connect() -> psycopg.Connection[TupleRow]:
		return open_connection(database.socket, database.production, Role.INTRANET)

	points = plugins.active().points

	@contextmanager
	def grid_of() -> Iterator[GridRepository]:
		with connect() as connection:
			yield PostgresGrid(connection, points)

	intranet = guarded(configuration.intranet, production=INTRANET_UNIT_FILE.exists())
	sessions = PostgresSessions(connect)
	catalogue = PostgresCatalogue(connect)
	antenna = PostgresAntenna(connect)
	portal = Portal(intranet, sessions, key=configuration.parameters.key)
	api = ApiV1(portal, catalogue, antenna, configuration.player.intranet_socket, grid_of=grid_of)
	pages = Pages(
		portal,
		antenna,
		configuration.player.intranet_socket,
		configuration.metadata.public_text,
		icon=configuration.interface.icon,
		grid_of=grid_of,
	)
	# Les pages et les routes des plugins (https://github.com/dascritch/machincast/issues/588).
	extensions = Extensions(
		portal,
		configuration.player.intranet_socket,
		configuration.metadata.public_text,
		points.collect(POINT),
		grid_of=grid_of,
	)
	pages.navigation = extensions.navigation
	api.plugin_operations = extensions.operations
	pages.home_sections = extensions.home
	# Les gabarits des plugins chargés surchargent ceux de l'intranet (https://github.com/dascritch/machincast/issues/597).
	directories = []
	for plugin in plugins.active().plugins.values():
		directories.append(plugin.directory)
	rendering.configure(rendering.plugin_directories(directories))
	routes = {**portal.routes(), **api.routes(), **pages.shared_routes(), **extensions.api_routes()}
	if WEB_SPACE in offered:
		routes.update({**pages.routes(), **extensions.page_routes()})
	return Application(routes)


def own_options(analyser: argparse.ArgumentParser) -> None:
	analyser.add_argument(
		"--service",
		action="store_true",
		help=_(
			"only answers nginx, through its socket, as its service runs it; without it, answers this computer only"
		),
	)
	analyser.add_argument(
		"--keep-open",
		action="store_true",
		help=_("keeps the terminal open after an error, until it is closed: for the window that the interface opens"),
	)


def run(configuration: Configuration, options: argparse.Namespace) -> int:
	"""serve, et, avec --keep-open, le terminal gardé ouvert sur l'erreur qui l'arrête."""
	code = serve_intranet(configuration, plugins.active().offered, service=options.service)
	if (code != 0) and (options.keep_open):
		stay_open(STOPPED_ON_ERROR)
	return code


def serve_intranet(configuration: Configuration, offered: Collection[str], *, service: bool) -> int:
	"""Éteint, ou sans le plugin « api », s'arrête aussitôt ; allumé, dit où il répond, puis sert jusqu'à SIGTERM ou SIGINT, son PID noté : nginx
	seulement, lancé par son service, ou le poste seulement. Le code de sortie."""
	settings = configuration.intranet
	refusal = process.refusal(settings, offered)
	if refusal != "":
		log.error(refusal)
		return DISABLED_CODE
	served: Any = application(configuration, offered)
	config = on_this_computer(settings.port)
	said = _("intranet on {address}, for this computer only").format(address=network.local(settings.port))
	if service:
		socket = web_socket(system_nginx=settings.system_nginx)
		served = trusting_nginx(served)
		config = behind_nginx(socket)
		said = _("intranet behind nginx, on {socket}").format(socket=socket)
	log.info(said)
	with process.recorded():
		asyncio.run(_serve(served, config))
	return 0


async def _serve(application: Any, config: Config) -> None:
	stopped = asyncio.Event()
	loop = asyncio.get_running_loop()
	for received in (signal.SIGTERM, signal.SIGINT):
		loop.add_signal_handler(received, stopped.set)
	await serve(application, config, shutdown_trigger=stopped.wait)


def main(arguments: Sequence[str] | None = None) -> int:
	return launch(EXECUTABLE, DESCRIPTION, arguments, run, own_options)


if __name__ == "__main__":
	raise SystemExit(main())
