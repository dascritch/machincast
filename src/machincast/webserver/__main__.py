"""Machin_webserver : le serveur intranet et son API, en HTTPS seulement (https://github.com/dascritch/machincast/issues/538).

Éteint par défaut : il refuse de démarrer tant que intranet.enabled n'est pas vrai, ce que règle la page « Intranet »
des paramètres du service, ou que le plugin virtuel « api » n'est pas activé
(https://github.com/dascritch/machincast/issues/999) ; ses pages, elles, demandent aussi « web_space ». Il écoute sur
intranet.address et intranet.port, en TLS ; une connexion en clair n'obtient aucune réponse HTTP. Sans certificat
donné, il utilise celui qu'il génère dans son répertoire d'état (machincast.webserver.certificate) : STATE_DIRECTORY
sous systemd, ~/.local/state/machincast/webserver sinon.

Il s'arrête proprement sur SIGTERM ou SIGINT. Tant qu'il sert, son PID est noté dans son répertoire d'état
(machincast.webserver.process), où l'interface le retrouve pour l'arrêter. Avec --keep-open, pour le terminal que
lance l'interface sans le service (https://github.com/dascritch/machincast/issues/544), un arrêt sur une erreur garde
la fenêtre ouverte sur sa raison.
"""

import argparse
import asyncio
import dataclasses
import ipaddress
import logging
import signal
import ssl
from collections.abc import Collection, Sequence
from typing import Any

import psycopg
from hypercorn.asyncio import serve
from hypercorn.config import Config
from psycopg.rows import TupleRow

from machincast import plugins
from machincast.cli import launch
from machincast.configuration import Configuration, Intranet
from machincast.database import Role, open_connection
from machincast.i18n import _
from machincast.maintenance import stay_open
from machincast.service import INTRANET_UNIT_FILE
from machincast.webserver import certificate, network, process, rendering
from machincast.webserver.api import ApiV1
from machincast.webserver.app import Intranet as Application
from machincast.webserver.extensions import POINT, Extensions
from machincast.webserver.pages import Pages
from machincast.webserver.portal import Portal

log = logging.getLogger(__name__)

EXECUTABLE = "Machin_webserver"
DESCRIPTION = _("Serves the intranet and its API of MachinCast, in HTTPS only, when it is switched on.")
DISABLED_CODE = 4
"""Éteint dans la configuration, ou sans le plugin API : un autre code que celui d'une configuration invalide, 2, que
systemd ne doit pas prendre pour un arrêt voulu."""
API = "api"
"""Le plugin virtuel sans lequel rien n'est servi (https://github.com/dascritch/machincast/issues/999)."""
WEB_SPACE = "web_space"
"""Le plugin virtuel qui ouvre les pages, celles des plugins comprises : sans lui, il n'y a que la connexion et l'API."""
FAILURE_CODE = 1
STOPPED_ON_ERROR = _("Machin webserver stopped on an error: this window stays open, close it whenever you want.")


def pair(settings: Intranet) -> certificate.Pair:
	"""Le certificat donné, ou celui que Machin webserver génère, refait s'il ne couvre plus le poste."""
	if (settings.certificate is not None) and (settings.key is not None):
		return certificate.Pair(settings.certificate, settings.key)
	generated = certificate.default(process.state_directory())
	certificate.ensure(generated, network.names(), network.addresses())
	return generated


def bind(settings: Intranet) -> str:
	"""« adresse:port », une adresse IPv6 entre crochets."""
	if ipaddress.ip_address(settings.address).version == 6:
		return f"[{settings.address}]:{settings.port}"
	return f"{settings.address}:{settings.port}"


def server_configuration(settings: Intranet, chosen: certificate.Pair) -> Config:
	"""Hypercorn en TLS seulement : aucune adresse en clair."""
	config = Config()
	config.bind = [bind(settings)]
	config.insecure_bind = []
	config.certfile = str(chosen.certificate)
	config.keyfile = str(chosen.key)
	config.accesslog = None
	config.errorlog = logging.getLogger("machincast.webserver.server")
	config.server_names = []
	config.include_server_header = False
	return config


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
	"""L'application de l'intranet, sur la base de production, au rôle machincast_webserver. offered : les plugins chargés,
	qui disent si ses pages sont servies ; rien d'autre ne les ouvre
	(https://github.com/dascritch/machincast/issues/999)."""
	database = configuration.database

	def connect() -> psycopg.Connection[TupleRow]:
		return open_connection(database.socket, database.production, Role.INTRANET)

	portal = Portal(guarded(configuration.intranet, production=INTRANET_UNIT_FILE.exists()), connect)
	api = ApiV1(portal, connect, configuration.player.intranet_socket)
	pages = Pages(
		portal,
		connect,
		configuration.player.intranet_socket,
		configuration.metadata.public_text,
		icon=configuration.interface.icon,
	)
	# Les pages et les routes des plugins (https://github.com/dascritch/machincast/issues/588).
	extensions = Extensions(
		portal,
		connect,
		configuration.player.intranet_socket,
		configuration.metadata.public_text,
		plugins.active().points.collect(POINT),
	)
	pages.navigation = extensions.navigation
	api.plugin_operations = extensions.operations
	pages.home_sections = extensions.home
	# Les gabarits des plugins chargés surchargent ceux de l'intranet (https://github.com/dascritch/machincast/issues/597).
	directories = []
	for plugin in plugins.active().plugins:
		directories.append(plugin.directory)
	rendering.configure(rendering.plugin_directories(directories))
	routes = {**portal.routes(), **api.routes(), **pages.shared_routes(), **extensions.api_routes()}
	if WEB_SPACE in offered:
		routes.update({**pages.routes(), **extensions.page_routes()})
	return Application(routes)


def own_options(analyser: argparse.ArgumentParser) -> None:
	analyser.add_argument(
		"--keep-open",
		action="store_true",
		help=_("keeps the terminal open after an error, until it is closed: for the window that the interface opens"),
	)


def run(configuration: Configuration, options: argparse.Namespace) -> int:
	"""serve, et, avec --keep-open, le terminal gardé ouvert sur l'erreur qui l'arrête."""
	code = serve_intranet(configuration, plugins.active().names())
	if (code != 0) and (options.keep_open):
		stay_open(STOPPED_ON_ERROR)
	return code


def serve_intranet(configuration: Configuration, offered: Collection[str]) -> int:
	"""Éteint, ou sans le plugin API parmi les plugins chargés (offered), s'arrête aussitôt ; allumé, prend son
	certificat, dit l'adresse à donner et l'empreinte du certificat, puis sert jusqu'à SIGTERM ou SIGINT, son PID noté.
	Le code de sortie."""
	settings = configuration.intranet
	if not settings.enabled:
		log.error(_("the intranet is switched off: intranet.enabled, or the « Intranet » page of the service settings"))
		return DISABLED_CODE
	if API not in offered:
		log.error(
			_(
				"the intranet does not start without the plugin “api”, and has no pages without the plugin “web_space”: "
				"plugins.enabled, or the “Plugins” page of the service settings"
			)
		)
		return DISABLED_CODE
	try:
		chosen = pair(settings)
	except (OSError, ValueError) as error:
		log.error(_("no TLS certificate for the intranet: {error}").format(error=error))
		return FAILURE_CODE
	log.info(
		_("intranet on {addresses}, certificate {fingerprint}").format(
			addresses=", ".join(network.to_give(settings.address, settings.port)),
			fingerprint=certificate.fingerprint(chosen.certificate),
		)
	)
	with process.recorded():
		asyncio.run(_serve(application(configuration, offered), server_configuration(settings, chosen)))
	return 0


CLOSED_BY_THE_BROWSER = "APPLICATION_DATA_AFTER_CLOSE_NOTIFY"
"""L'erreur SSL d'une connexion que le navigateur a déjà fermée, mais où il envoie encore des données
(https://github.com/dascritch/machincast/issues/572)."""


def exception_handler(loop: asyncio.AbstractEventLoop, context: dict[str, Any]) -> None:
	"""Ce qu'asyncio écrit d'une exception qu'un rappel n'a pas rattrapée, sauf l'erreur SSL d'une connexion déjà
	fermée par le navigateur : Hypercorn ne la rattrape pas en fermant la connexion, qui est déjà finie, et rien n'est
	perdu."""
	error = context.get("exception")
	if (isinstance(error, ssl.SSLError)) and (
		(getattr(error, "reason", None) == CLOSED_BY_THE_BROWSER) or (CLOSED_BY_THE_BROWSER in str(error))
	):
		return
	loop.default_exception_handler(context)


async def _serve(application: Application, config: Config) -> None:
	stopped = asyncio.Event()
	loop = asyncio.get_running_loop()
	loop.set_exception_handler(exception_handler)
	for received in (signal.SIGTERM, signal.SIGINT):
		loop.add_signal_handler(received, stopped.set)
	await serve(application, config, shutdown_trigger=stopped.wait)  # type: ignore[arg-type]


def main(arguments: Sequence[str] | None = None) -> int:
	return launch(EXECUTABLE, DESCRIPTION, arguments, run, own_options)


if __name__ == "__main__":
	raise SystemExit(main())
