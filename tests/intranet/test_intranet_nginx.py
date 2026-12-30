"""Scénarios de nginx devant l'intranet, et de son certificat (https://github.com/dascritch/machincast/issues/1183)."""

import asyncio
import http.client
import logging
import os
import shutil
import signal
import socket
import ssl
import subprocess
import sys
import threading
import time
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from hypercorn.asyncio import serve
from pytest_bdd import given, parsers, scenarios, then, when

from machincast import log, service
from machincast.configuration import Intranet, load
from machincast.webserver import __main__ as server
from machincast.webserver import certificate, network, nginx
from machincast.webserver.app import Intranet as App
from machincast.webserver.app import Request, Response
from tests import intranet_launch
from tests.intranet_launch import EXECUTABLE, STARTUP, Context, ask, free_port, marks, write_configuration

context = intranet_launch.context

scenarios("intranet_nginx.feature")


@given(parsers.parse("l'outil « {tool} » du poste"))
def tool(tool: str) -> None:
	if shutil.which(tool, path="/usr/sbin:/usr/bin") is None:
		pytest.skip(f"{tool} absent du poste")


# ─── Certificat ────────────────────────────────────────────


@when(
	parsers.re(r"le certificat de l'intranet est assuré pour les noms (?P<names>.+) et les adresses (?P<addresses>.+)")
)
def ensure(context: Context, names: str, addresses: str) -> None:
	context.pair = certificate.default(context.state)
	context.generated.append(certificate.ensure(context.pair, marks(names), marks(addresses)))


@then("un certificat a été généré")
def generated_one(context: Context) -> None:
	assert context.generated == [True]


@then("un seul certificat a été généré")
def generated_once(context: Context) -> None:
	assert context.generated == [True, False]


@then("deux certificats ont été générés")
def generated_twice(context: Context) -> None:
	assert context.generated == [True, True]


def _certificate_text(context: Context) -> str:
	assert context.pair is not None
	return subprocess.run(
		["openssl", "x509", "-in", str(context.pair.certificate), "-noout", "-text"],
		capture_output=True,
		text=True,
		check=True,
	).stdout


@then(parsers.re(r"le certificat nomme (?P<entries>.+)"))
def names_listed(context: Context, entries: str) -> None:
	text = _certificate_text(context)
	for entry in marks(entries):
		assert entry in text, (entry, text)


@then("le certificat est un certificat de serveur, auto-signé, valable 825 jours")
def server_certificate(context: Context) -> None:
	text = _certificate_text(context)
	assert "TLS Web Server Authentication" in text
	assert "CA:FALSE" in text
	assert context.pair is not None
	dates = subprocess.run(
		["openssl", "x509", "-in", str(context.pair.certificate), "-noout", "-startdate", "-enddate"],
		capture_output=True,
		text=True,
		check=True,
	).stdout
	start, end = dates.splitlines()
	parsed = []
	for line in (start, end):
		parsed.append(ssl.cert_time_to_seconds(line.partition("=")[2]))
	assert round((parsed[1] - parsed[0]) / 86400) == certificate.DAYS
	issuer = subprocess.run(
		["openssl", "verify", "-CAfile", str(context.pair.certificate), str(context.pair.certificate)],
		capture_output=True,
		text=True,
		check=False,
	)
	assert issuer.returncode == 0, issuer.stdout + issuer.stderr


@then("seule le compte peut lire la clé du certificat")
def private_key(context: Context) -> None:
	assert context.pair is not None
	assert context.pair.key.stat().st_mode & 0o777 == 0o600


@given("un certificat donné dans la configuration de l'intranet")
def certificate_given(context: Context) -> None:
	path = write_configuration(
		context, '[intranet]\nenabled = true\ncertificate = "donne/cert.pem"\nkey = "donne/cle.pem"\n'
	)
	given_pair = certificate.Pair(context.directory / "donne" / "cert.pem", context.directory / "donne" / "cle.pem")
	certificate.generate(given_pair, ["ailleurs"], ["192.0.2.1"])
	context.configuration = load(path)
	context.pair = given_pair


@when("le certificat de nginx est choisi")
def choose(context: Context, monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setenv("STATE_DIRECTORY", str(context.state))
	before = context.pair.certificate.read_bytes()  # type: ignore[union-attr]
	assert context.configuration is not None
	chosen = nginx.pair(context.configuration.intranet)
	assert context.pair is not None
	assert chosen == context.pair
	assert context.pair.certificate.read_bytes() == before


@then("il prend le certificat donné, sans en générer")
def none_generated(context: Context) -> None:
	assert not (context.state).exists()


@given(parsers.re(r"le poste « (?P<name>[^»]+) », aux adresses (?P<addresses>.+)"))
def computer(monkeypatch: pytest.MonkeyPatch, name: str, addresses: str) -> None:
	found = [*marks(addresses), network.LOOPBACK]
	monkeypatch.setattr(network, "addresses", lambda: found)
	monkeypatch.setattr(network, "names", lambda: [name, "localhost"])


@then(parsers.re(r"les adresses à donner pour « (?P<address>[^»]+) », port (?P<port>\d+), sont (?P<expected>.+)"))
def to_give(address: str, port: str, expected: str) -> None:
	assert network.to_give(address, int(port)) == marks(expected)


# ─── Configuration de nginx ────────────────────────────────


@when(
	parsers.parse("la configuration de nginx est écrite pour l'adresse « {address} », port {port:d}"),
	target_fixture="written",
)
def written(context: Context, address: str, port: int) -> list[str]:
	text = nginx.configuration(Intranet(enabled=True, address=address, port=port), context.directory, context.web / "s")
	return [line.strip() for line in text.splitlines()]


@then(parsers.parse("nginx n'écoute que « {listened} »"))
def only_listens(written: list[str], listened: str) -> None:
	assert [line for line in written if line.startswith("listen")] == [f"listen {listened};"]


@then("il passe tout à la socket de Machin webserver")
def passes_everything(context: Context, written: list[str]) -> None:
	assert [line for line in written if line.startswith("location")] == ["location / {", "location @plain {"]
	assert f"proxy_pass http://unix:{context.web / 's'};" in written


# ─── Son lancement ─────────────────────────────────────────


def _launch_nginx(
	context: Context, section: str, plugins: Sequence[str] = ("api", "web_space"), **environment: str
) -> None:
	"""Comme l'unité machincast-nginx.service. Lancé par root, comme dans un conteneur, nginx passerait ses requêtes sous
	un autre compte, ce que ne fait jamais l'unité : root les garde."""
	runtime = context.directory / "nginx"
	runtime.mkdir(exist_ok=True)
	if os.getuid() == 0:
		same_account = context.directory / "nginx-root"
		same_account.write_text(f"#!/bin/sh\nexec {nginx.NGINX} -g 'user root;' \"$@\"\n", encoding="utf-8")
		same_account.chmod(0o755)
		environment.setdefault(nginx.NGINX_ENVIRONMENT, str(same_account))
	path = write_configuration(context, f"[intranet]\n{section}\n", plugins)
	command = [sys.executable, "-m", "machincast.webserver.nginx", "--config", str(path)]
	context.front = intranet_launch.launch(context, command, RUNTIME_DIRECTORY=str(runtime), **environment)


@when("je lance nginx pour l'intranet éteint")
def launch_disabled(context: Context) -> None:
	_launch_nginx(context, "enabled = false")


@when("je lance nginx pour l'intranet allumé, sans aucun plugin")
def launch_without_plugin(context: Context) -> None:
	_launch_nginx(context, "enabled = true", ())


@when("je lance nginx avec un certificat donné qui n'existe pas")
def launch_without_certificate(context: Context) -> None:
	_launch_nginx(context, 'enabled = true\ncertificate = "absent.pem"\nkey = "absent-cle.pem"')


@when("je lance nginx sur un poste qui n'a pas nginx")
def launch_without_nginx(context: Context) -> None:
	_launch_nginx(context, "enabled = true", **{nginx.NGINX_ENVIRONMENT: str(context.directory / "nginx-absent")})


@given("un répertoire des logs que le compte ne traverse pas")
def closed_logs(context: Context, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Imité : root, qui joue parfois les tests, traverse tout."""
	closed = context.directory / "logs"
	closed.mkdir()
	monkeypatch.setenv(log.ENVIRONMENT, str(closed))
	real_stat, real_access = os.stat, os.access

	def refuses(path: str | Path, *rest: Any, **options: Any) -> os.stat_result:
		if str(path).startswith(f"{closed}/"):
			raise PermissionError(13, "Permission denied", str(path))
		return real_stat(path, *rest, **options)

	monkeypatch.setattr(os, "stat", refuses)
	monkeypatch.setattr(os, "access", lambda path, mode: (str(path) != str(closed)) and (real_access(path, mode)))


@when("nginx prépare son journal", target_fixture="handlers")
def configure_log() -> list[logging.Handler]:
	return list(log.configure(nginx.EXECUTABLE).handlers)


@then("il n'a que ses sorties, sans fichier")
def no_file(handlers: list[logging.Handler]) -> None:
	assert [handler for handler in handlers if isinstance(handler, logging.FileHandler)] == []


@then(parsers.parse("le lancement de nginx s'arrête avec le code {code:d}, et dit « {text} »"))
def launch_stopped(context: Context, code: int, text: str) -> None:
	assert context.front is not None
	said = context.front.communicate(timeout=STARTUP)[0]
	assert (context.front.returncode, text in said) == (code, True), said


# ─── nginx et Machin webserver ensemble ────────────────────


@when("le service lance Machin webserver, et nginx devant lui")
def launch_both(context: Context) -> None:
	context.port = free_port()
	section = f'enabled = true\naddress = "127.0.0.1"\nport = {context.port}'
	_launch_nginx(context, section)
	command = [str(EXECUTABLE), "--config", str(context.directory / "machincast.toml"), "--service"]
	context.process = intranet_launch.launch(context, command)
	assert context.front is not None
	intranet_launch.wait_until(context.process, lambda: intranet_launch.to_webserver(context))
	intranet_launch.wait_until(context.front, lambda: intranet_launch.to_port(context))


def _over_tls(context: Context, method: str, path: str, headers: dict[str, str], body: bytes = b"") -> int:
	secured = ssl.create_default_context(cafile=str(certificate.default(context.state).certificate))
	connected = secured.wrap_socket(intranet_launch.to_port(context), server_hostname="127.0.0.1")
	ask(context, connected, method, path, headers, body)
	assert context.response is not None
	return context.response.status


@then(parsers.parse("une requête HTTPS « {method} {path} » reçoit {status:d}, une page « {title} »"))
def https_request(context: Context, method: str, path: str, status: int, title: str) -> None:
	assert _over_tls(context, method, path, {}) == status, context.body
	assert title.encode() in context.body


@then("la réponse demande de rester en HTTPS, une seule fois")
def stays_encrypted(context: Context) -> None:
	assert context.response is not None
	assert context.response.headers.get_all("strict-transport-security") == ["max-age=31536000"]


@then("la réponse ne dit pas la version de nginx")
def no_version(context: Context) -> None:
	assert context.response is not None
	assert context.response.getheader("server") == "nginx"


@then("une requête en HTTP clair ne reçoit aucune réponse HTTP")
def plain(context: Context) -> None:
	connection = http.client.HTTPConnection("127.0.0.1", context.port, timeout=5)
	with pytest.raises((http.client.HTTPException, OSError)):
		connection.request("GET", "/")
		connection.getresponse()
	connection.close()


@then("le lancement de nginx a donné l'adresse à donner et l'empreinte du certificat")
def journal_address(context: Context) -> None:
	said = intranet_launch.stop(context.front)
	assert f"https://127.0.0.1:{context.port}/" in said, said
	assert certificate.fingerprint(certificate.default(context.state).certificate) in said, said


FORM = {"Content-Type": "application/x-www-form-urlencoded"}
WRONG = b"name=regie&password=faux"


@pytest.fixture
def echo(context: Context) -> Iterator[None]:
	"""Machin webserver, réduit à une page qui dit ce qu'il a reçu, derrière la même socket."""

	async def says(request: Request) -> Response:
		return Response(200, f"{request.client} {request.host()} {request.encrypted}".encode())

	stopped = threading.Event()

	async def serves() -> None:
		async def until_stopped() -> None:
			await asyncio.to_thread(stopped.wait)

		config = server.behind_nginx(context.web / service.WEB_SOCKET)
		await serve(server.trusting_nginx(App({("GET", "/"): says})), config, shutdown_trigger=until_stopped)

	running = threading.Thread(target=lambda: asyncio.run(serves()))
	running.start()
	yield
	stopped.set()
	running.join(STARTUP)


@when(
	parsers.parse(
		"nginx passe la requête d'un client qui se dit à l'adresse « {address} », pour l'hôte « {host} »",
	)
)
def forged(context: Context, echo: None, address: str, host: str) -> None:
	context.port = free_port()
	_launch_nginx(context, f'enabled = true\naddress = "127.0.0.1"\nport = {context.port}')
	assert context.front is not None
	intranet_launch.wait_until(context.front, lambda: intranet_launch.to_port(context))
	headers = {
		"X-Forwarded-For": address,
		"X-Real-IP": address,
		"Forwarded": f"for={address};host={host}",
		"X-Forwarded-Host": host,
		"X-Forwarded-Proto": "http",
	}
	assert _over_tls(context, "GET", "/", headers) == 200, context.body


@then(parsers.parse("Machin webserver la reçoit en HTTPS de « {address} », pour l'hôte « {host} »"))
def received(context: Context, address: str, host: str) -> None:
	assert context.body.decode() == f"{address} {host}:{context.port} True"


@then(parsers.parse("un formulaire de « {site} », qui se dit envoyé pour « {claimed} », reçoit {status:d}"))
def foreign_form(context: Context, site: str, claimed: str, status: int) -> None:
	headers = {**FORM, "Origin": f"https://{site}", "X-Forwarded-Host": claimed}
	assert _over_tls(context, "POST", "/login", headers, WRONG) == status, context.body


@then(parsers.parse("un formulaire de {size:d} octets reçoit {status:d}"))
def large_form(context: Context, size: int, status: int) -> None:
	assert _over_tls(context, "POST", "/login", FORM, b"a" * size) == status, context.body


@when("nginx reçoit SIGTERM")
def terminate(context: Context) -> None:
	assert context.front is not None
	context.front.send_signal(signal.SIGTERM)


@then(parsers.parse("nginx s'arrête avec le code {code:d}"))
def front_stopped(context: Context, code: int) -> None:
	assert context.front is not None
	said = context.front.communicate(timeout=STARTUP)[0]
	assert context.front.returncode == code, said


# ─── Le nginx du poste, à la place de celui de MachinCast ──


@when(parsers.parse("je charge la configuration de l'intranet, avec : {values}"))
def load_intranet(context: Context, values: str) -> None:
	context.configuration = load(write_configuration(context, "[intranet]\n" + "\n".join(values.split(", ")) + "\n"))


@then(parsers.re(r"l'intranet passe par (?P<chosen>son propre nginx|le nginx du poste)"))
def chosen_nginx(context: Context, chosen: str) -> None:
	assert context.configuration is not None
	assert context.configuration.intranet.system_nginx is (chosen == "le nginx du poste")


SYSTEM_NGINX = """{account}
pid {directory}/poste.pid;
error_log {directory}/poste.log;
events {{}}
http {{
	access_log off;
	client_body_temp_path {directory}/poste-body;
	proxy_temp_path {directory}/poste-proxy;
	fastcgi_temp_path {directory}/poste-fastcgi;
	uwsgi_temp_path {directory}/poste-uwsgi;
	scgi_temp_path {directory}/poste-scgi;
	server {{ listen 127.0.0.1:{port}; return 200 "un autre site"; }}
	include {runtime}/site*.conf;
}}
"""
"""Ses fichiers temporaires sont ceux du test : le compte qui lance les tests n'écrit pas dans /var/lib/nginx."""


@dataclass
class SystemNginx:
	"""Le nginx du poste, et systemctl, qui le fait relire sa configuration."""

	port: int
	commands: Path


def _imitate_systemctl(context: Context, script: str) -> Path:
	commands = context.directory / "commandes"
	commands.mkdir()
	(commands / "systemctl").write_text(f"#!/bin/sh\n{script}\n", encoding="utf-8")
	(commands / "systemctl").chmod(0o755)
	return commands


@given("un nginx du poste, qui sert déjà un autre site", target_fixture="system_nginx")
def running_system_nginx(context: Context) -> Iterator[SystemNginx]:
	port = free_port()
	account = ""
	if os.getuid() == 0:
		account = "user root;"
	configuration = context.directory / "poste.conf"
	configuration.write_text(
		SYSTEM_NGINX.format(
			account=account, directory=context.directory, port=port, runtime=context.directory / "nginx"
		),
		encoding="utf-8",
	)
	command = [nginx.NGINX, "-e", "stderr", "-c", str(configuration)]
	commands = _imitate_systemctl(
		context, f'case "$*" in "--job-mode=fail "*"reload nginx.service") exec {" ".join(command)} -s reload ;; esac'
	)
	launched = intranet_launch.launch(context, [*command, "-g", "daemon off;"])
	intranet_launch.wait_until(launched, lambda: socket.create_connection(("127.0.0.1", port), timeout=5))
	yield SystemNginx(port, commands)
	intranet_launch.stop(launched)


@given("un nginx du poste à l'arrêt", target_fixture="system_nginx")
def stopped_system_nginx(context: Context) -> SystemNginx:
	script = 'echo "nginx.service is not active, cannot reload." >&2; exit 1'
	return SystemNginx(0, _imitate_systemctl(context, script))


@given("un autre programme sur le port de l'intranet")
def occupied(context: Context) -> Iterator[None]:
	with socket.create_server(("127.0.0.1", 0)) as listening:
		context.port = listening.getsockname()[1]
		yield


@when("le service lance l'intranet par le nginx du poste")
def launch_through_system(context: Context, system_nginx: SystemNginx) -> None:
	context.port = (context.port) or (free_port())
	section = f'enabled = true\nsystem_nginx = true\naddress = "127.0.0.1"\nport = {context.port}'
	_launch_nginx(context, section, PATH=f"{system_nginx.commands}:{os.environ['PATH']}")


@when("le service lance Machin webserver, et l'intranet par le nginx du poste")
def launch_both_through_system(context: Context, system_nginx: SystemNginx) -> None:
	launch_through_system(context, system_nginx)
	command = [str(EXECUTABLE), "--config", str(context.directory / "machincast.toml"), "--service"]
	context.process = intranet_launch.launch(context, command)
	assert context.front is not None
	intranet_launch.wait_until(context.process, lambda: intranet_launch.to_webserver(context))
	intranet_launch.wait_until(context.front, lambda: intranet_launch.to_port(context))


@then("l'autre site du poste répond toujours")
def other_site(system_nginx: SystemNginx) -> None:
	connection = http.client.HTTPConnection("127.0.0.1", system_nginx.port, timeout=5)
	connection.request("GET", "/")
	assert connection.getresponse().read() == b"un autre site"
	connection.close()


@then("rien ne répond plus sur le port de l'intranet")
def port_closed(context: Context) -> None:
	"""nginx relit sa configuration sans se faire attendre."""
	deadline = time.monotonic() + STARTUP
	while (_answers(context)) and (time.monotonic() < deadline):
		time.sleep(0.05)
	assert not _answers(context)


def _answers(context: Context) -> bool:
	try:
		intranet_launch.to_port(context).close()
	except OSError:
		return False
	return True


@then("son site n'est plus proposé au nginx du poste")
def site_removed(context: Context) -> None:
	assert list((context.directory / "nginx").glob("site*.conf")) == []


@when(parsers.re(r"le service lance Machin webserver, (?P<choice>avec|sans) le nginx du poste"))
def launch_webserver(context: Context, choice: str) -> None:
	path = write_configuration(context, f"[intranet]\nenabled = true\nsystem_nginx = {str(choice == 'avec').lower()}\n")
	context.process = intranet_launch.launch(context, [str(EXECUTABLE), "--config", str(path), "--service"])
	intranet_launch.wait_until(context.process, lambda: intranet_launch.to_webserver(context))


@then(parsers.parse("sa socket n'est que dans le répertoire « {name} »"))
def socket_only_in(context: Context, name: str) -> None:
	assert list(context.directory.glob("web*/*")) == [context.directory / name / service.WEB_SOCKET]
