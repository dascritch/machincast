"""nginx, devant Machin webserver : lui seul répond au réseau, en HTTPS seulement
(https://github.com/dascritch/machincast/issues/1183).

L'unité machincast-nginx.service lance ce module, sous son propre compte, machincast-nginx : il choisit le certificat,
écrit la configuration de nginx d'après la section [intranet], puis laisse sa place à nginx, dans le même processus.
Machin webserver n'a ainsi ni port ouvert, ni la clé du certificat. nginx lui passe chaque requête par une socket Unix,
que seuls leurs deux comptes ouvrent, avec l'adresse, l'hôte et le protocole qu'il a vus : ce qu'un client en dit
lui-même est remplacé.

C'est un nginx à part : ni la configuration, ni la marche d'un nginx ou d'un Apache du poste ne sont touchées ; intranet.system_nginx
choisit celui du poste à sa place (machincast.webserver.system_nginx). Une requête en clair n'obtient aucune réponse. Il
refuse de démarrer, avec le même code que Machin webserver, tant que intranet.enabled n'est pas vrai, ou que le plugin
« api » n'est pas activé (https://github.com/dascritch/machincast/issues/999) : il garderait sinon le port ouvert, sans rien derrière.
"""

import ipaddress
import logging
import os
import textwrap
from collections.abc import Collection, Sequence
from pathlib import Path

from machincast import plugins, service
from machincast.cli import launch
from machincast.configuration import Configuration, Intranet
from machincast.i18n import _
from machincast.webserver import certificate, network, process, system_nginx
from machincast.webserver.app import MAXIMUM_BODY

EXECUTABLE = "machincast.webserver.nginx"
log = logging.getLogger(EXECUTABLE)
"""Par son nom : lancé par python -m, __name__ est « __main__ », hors du journal de MachinCast."""
DESCRIPTION = _("Runs nginx in front of Machin webserver: it alone answers the network, in HTTPS only.")
NGINX = "/usr/sbin/nginx"
NGINX_ENVIRONMENT = "MACHINCAST_NGINX"
"""La variable d'environnement qui le remplace, pour les scénarios."""
CONFIGURATION = "nginx.conf"
FAILURE_CODE = 1
MISSING_CODE = 127


def pair(settings: Intranet) -> certificate.Pair:
	"""Le certificat donné, ou celui que MachinCast génère, refait s'il ne couvre plus le poste."""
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


def server(settings: Intranet, directory: Path, socket: Path) -> str:
	"""Le site de l'intranet, pour ce nginx ou celui du poste. Son certificat et sa clé sont, dans directory, des liens :
	leur vrai chemin peut avoir des caractères que nginx interprète, comme « $ »."""
	return f"""server {{
	listen {bind(settings)} ssl;
	ssl_certificate {directory}/{certificate.CERTIFICATE};
	ssl_certificate_key {directory}/{certificate.KEY};
	ssl_protocols TLSv1.2 TLSv1.3;
	server_tokens off;
	# The connections are in the journal of Machin webserver.
	access_log off;
	client_max_body_size {MAXIMUM_BODY};
	client_header_timeout 10s;
	client_body_timeout 10s;
	# A request in plain HTTP gets no answer.
	error_page 497 = @plain;

	location / {{
		proxy_pass http://unix:{socket};
		# What nginx saw, never what the client says of itself.
		proxy_set_header Host $http_host;
		proxy_set_header X-Forwarded-Host $http_host;
		proxy_set_header X-Forwarded-For $remote_addr;
		proxy_set_header X-Forwarded-Proto https;
	}}

	location @plain {{
		return 444;
	}}
}}
"""


def configuration(settings: Intranet, directory: Path, socket: Path) -> str:
	"""La configuration du nginx de MachinCast, dont tous les fichiers sont dans directory."""
	return f"""# Written by MachinCast at each start of {service.NGINX_UNIT}: do not edit.
daemon off;
worker_processes 1;
pid {directory}/nginx.pid;
error_log stderr warn;

events {{
	worker_connections 256;
}}

http {{
	client_body_temp_path {directory}/body;
	proxy_temp_path {directory}/proxy;
	fastcgi_temp_path {directory}/fastcgi;
	uwsgi_temp_path {directory}/uwsgi;
	scgi_temp_path {directory}/scgi;

{textwrap.indent(server(settings, directory, socket), "	")}}}
"""


def _linked(target: Path, link: Path) -> None:
	"""link mène à target, que ce compte peut lire ; lève OSError, qui la nomme, sinon."""
	target.open("rb").close()
	link.symlink_to(target)


def prepare(directory: Path, settings: Intranet, offered: Collection[str]) -> int:
	"""Le certificat de l'intranet, prêt dans directory ; le code de sortie. offered : les fonctions qu'activent les
	plugins de la configuration."""
	refusal = process.refusal(settings, offered)
	if refusal != "":
		log.error(refusal)
		return process.DISABLED_CODE
	try:
		chosen = pair(settings)
		_linked(chosen.certificate, directory / certificate.CERTIFICATE)
		_linked(chosen.key, directory / certificate.KEY)
	except (OSError, ValueError) as error:
		log.error(_("no TLS certificate for the intranet: {error}").format(error=error))
		return FAILURE_CODE
	log.info(
		_("intranet on {addresses}, certificate {fingerprint}").format(
			addresses=", ".join(network.to_give(settings.address, settings.port)),
			fingerprint=certificate.fingerprint(chosen.certificate),
		)
	)
	return 0


def runtime() -> Path:
	"""Le répertoire d'exécution que systemd donne à l'unité, vide à chaque démarrage."""
	return Path(os.environ["RUNTIME_DIRECTORY"])


def prepared(found: Configuration, _options: object) -> int:
	"""Tout est prêt pour le nginx de MachinCast ; ou celui du poste a servi l'intranet, jusqu'à l'arrêt de l'unité."""
	settings, directory = found.intranet, runtime()
	code = prepare(directory, settings, plugins.enabled_functions(found))
	if code != 0:
		return code
	socket = service.web_socket(system_nginx=settings.system_nginx)
	if settings.system_nginx:
		site = server(settings, directory, socket)
		return system_nginx.serve(directory, settings, directory / certificate.CERTIFICATE, site)
	(directory / CONFIGURATION).write_text(configuration(settings, directory, socket), encoding="utf-8")
	return 0


def main(arguments: Sequence[str] | None = None) -> int:
	code = launch(EXECUTABLE, DESCRIPTION, arguments, prepared)
	directory = runtime()
	written = directory / CONFIGURATION
	if not written.exists():
		return code
	program = os.environ.get(NGINX_ENVIRONMENT, NGINX)
	try:
		os.execv(program, [program, "-e", "stderr", "-p", str(directory), "-c", str(written)])
	except OSError as error:
		log.error(_("nginx cannot be run, ./install.sh --service installs it: {error}").format(error=error))
	return MISSING_CODE


if __name__ == "__main__":
	raise SystemExit(main())
