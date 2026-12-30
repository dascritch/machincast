"""Scénarios du serveur intranet et de sa configuration
(https://github.com/dascritch/machincast/issues/538)."""

import logging
import os
import signal
import socket
import subprocess
import sys
import time
from collections.abc import Iterator
from pathlib import Path

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from machincast import log, service
from machincast.configuration import InvalidConfiguration, load
from machincast.player.state import StateSocket
from machincast.shared.protocol import player_pb2 as contract
from machincast.webserver import __main__ as server
from machincast.webserver import certificate, live, process
from machincast.webserver.app import Intranet as App
from machincast.webserver.app import Request, Response
from tests import intranet_launch
from tests.asgi_client import Answer, call
from tests.database_fixtures import sample_configuration_path
from tests.intranet_launch import EXECUTABLE, STARTUP, Context, ask, free_port, marks, write_configuration
from tests.timestamp import without_timestamp

context = intranet_launch.context

scenarios("intranet_server.feature")

# ─── Configuration ─────────────────────────────────────────


@when("je charge la configuration de test, sans section [intranet]")
def load_without(context: Context) -> None:
	context.configuration = load(write_configuration(context, ""))


@when(parsers.parse("je charge la configuration de test, avec dans [intranet] : {values}"))
def load_with(context: Context, values: str) -> None:
	lines = []
	for value in values.split(", "):
		lines.append(value)
	path = write_configuration(context, "[intranet]\n" + "\n".join(lines) + "\n")
	try:
		context.configuration = load(path)
	except InvalidConfiguration as error:
		context.error = str(error)


@then(
	parsers.parse(
		"l'intranet est éteint, écoute « {address} » sur le port {port:d}, et laisse {minutes:d} minutes pour valider"
		" une connexion"
	)
)
def defaults(context: Context, address: str, port: int, minutes: int) -> None:
	assert context.configuration is not None
	intranet = context.configuration.intranet
	assert (intranet.enabled, intranet.address, intranet.port, intranet.validation) == (False, address, port, minutes)


FIRST_LOGINS = {"sans validation": "none", "au pupitre": "desk", "au pupitre, avec un code": "desk_code"}
"""La sécurité de la première connexion, comme la disent les scénarios (https://github.com/dascritch/machincast/issues/600)."""


@when(parsers.re(r"Machin webserver prend ses réglages, (?P<installation>installé en service|sans le service)"))
def guarded(context: Context, caplog: pytest.LogCaptureFixture, installation: str) -> None:
	assert context.configuration is not None
	with caplog.at_level(logging.INFO):
		context.settings = server.guarded(
			context.configuration.intranet, production=installation == "installé en service"
		)
	context.journal = caplog.text


@then(parsers.parse("la première connexion se valide « {validation} »"))
def first_login(context: Context, validation: str) -> None:
	settings = context.settings
	if settings is None:
		assert context.configuration is not None
		settings = context.configuration.intranet
	assert settings.first_login == FIRST_LOGINS[validation]


SECOND_FACTORS = {"aucun": "none", "application d'authentification": "totp", "au pupitre": "desk"}
"""Le second facteur, comme le disent les scénarios (https://github.com/dascritch/machincast/issues/601)."""


@then(parsers.parse("le second facteur est « {factor} »"))
def second_factor(context: Context, factor: str) -> None:
	assert context.configuration is not None
	assert context.configuration.intranet.second_factor == SECOND_FACTORS[factor]


@then("son journal ne dit rien")
def journal_silent(context: Context) -> None:
	assert context.journal == "", context.journal


@then("l'intranet n'a pas de certificat donné")
def no_certificate(context: Context) -> None:
	assert context.configuration is not None
	assert (context.configuration.intranet.certificate, context.configuration.intranet.key) == (None, None)


@then(parsers.parse("la configuration est refusée en nommant « {key} »"))
def refused(context: Context, key: str) -> None:
	assert context.configuration is None
	assert key in context.error, context.error


@then(
	parsers.parse(
		"l'intranet est allumé, avec le certificat « {certificate_} » et la clé « {key} », à côté du fichier de"
		" configuration"
	)
)
def given_certificate(context: Context, certificate_: str, key: str) -> None:
	assert context.configuration is not None
	intranet = context.configuration.intranet
	assert intranet.enabled
	assert intranet.certificate == context.directory / certificate_
	assert intranet.key == context.directory / key


# ─── Serveur ───────────────────────────────────────────────


# ─── Serveur ───────────────────────────────────────────────


@when(parsers.re(r"je lance Machin webserver avec l'intranet allumé, et les plugins (?P<names>aucun|«.+)"))
def launch_with(context: Context, names: str) -> None:
	"""https://github.com/dascritch/machincast/issues/999"""
	context.port = free_port()
	enabled = marks(names)
	path = write_configuration(context, f"[intranet]\nenabled = true\nport = {context.port}\n", enabled)
	context.process = intranet_launch.launch(context, [str(EXECUTABLE), "--config", str(path)])
	if "api" in enabled:
		intranet_launch.wait_until(context.process, lambda: intranet_launch.to_port(context))


@when(parsers.re(r"(?P<who>je|le service) lance Machin webserver avec l'intranet (?P<state>allumé|éteint)$"))
def launch(context: Context, who: str, state: str) -> None:
	"""Le service donne --service ; sans lui, l'adresse d'écoute ne compte pas
	(https://github.com/dascritch/machincast/issues/1183)."""
	context.port = free_port()
	enabled = "true"
	if state == "éteint":
		enabled = "false"
	path = write_configuration(
		context, f'[intranet]\nenabled = {enabled}\naddress = "0.0.0.0"\nport = {context.port}\n'
	)
	command = [str(EXECUTABLE), "--config", str(path)]
	connected = intranet_launch.to_port
	if who == "le service":
		command.append("--service")
		connected = intranet_launch.to_webserver
	context.process = intranet_launch.launch(context, command)
	if state == "allumé":
		intranet_launch.wait_until(context.process, lambda: connected(context))


BY_NGINX = {"X-Forwarded-Proto": "https", "X-Forwarded-For": "10.0.0.31"}
"""Ce que nginx dit de la requête qu'il passe."""


@then(
	parsers.re(
		r"une requête HTTP « (?P<method>[A-Z]+) (?P<path>[^»]+) »(?: pour l'hôte « (?P<host>[^»]+) »)?"
		r"(?P<forged>, qui se dit venue de nginx en HTTPS,)? reçoit (?P<status>\d+)(?:, une page « (?P<title>[^»]+) »)?"
	)
)
def http_request(
	context: Context, method: str, path: str, host: str | None, forged: str | None, status: str, title: str | None
) -> None:
	"""https://github.com/dascritch/machincast/issues/1183"""
	headers = {"Host": f"{(host) or ('127.0.0.1')}:{context.port}"}
	if forged is not None:
		headers.update(BY_NGINX)
	ask(context, intranet_launch.to_port(context), method, path, headers)
	_answered(context, status, title)


@then(
	parsers.re(
		r"une requête de nginx « (?P<method>[A-Z]+) (?P<path>[^»]+) » reçoit (?P<status>\d+)"
		r"(?:, une page « (?P<title>[^»]+) »)?"
	)
)
def request_of_nginx(context: Context, method: str, path: str, status: str, title: str | None) -> None:
	ask(context, intranet_launch.to_webserver(context), method, path, {"Host": "10.0.0.12:8443", **BY_NGINX})
	_answered(context, status, title)


def _answered(context: Context, status: str, title: str | None) -> None:
	assert context.response is not None
	assert context.response.status == int(status), context.body
	assert ((title) or ("")).encode() in context.body


@then("Machin webserver n'écoute aucun port")
def no_port(context: Context) -> None:
	assert context.process is not None
	table = Path(f"/proc/{context.process.pid}/net/tcp").read_text(encoding="ascii")
	assert f":{context.port:04X} " not in table, table


@then("sa socket ne s'ouvre qu'à son compte et à son groupe")
def private_socket(context: Context) -> None:
	assert (context.web / service.WEB_SOCKET).stat().st_mode & 0o777 == 0o770


@then("la réponse a les en-têtes :")
def headers(context: Context, datatable: list[list[str]]) -> None:
	assert context.response is not None
	for name, value in datatable[1:]:
		assert context.response.getheader(name.strip()) == value.strip(), name


@then(parsers.parse("la réponse n'a pas l'en-tête « {name} »"))
def no_header(context: Context, name: str) -> None:
	assert context.response is not None
	assert context.response.getheader(name) is None


@then("Machin webserver n'écoute aucune autre adresse")
def only_loopback(context: Context) -> None:
	"""127.0.0.2, une adresse que tout poste Linux a, et que 0.0.0.0 écouterait."""
	with pytest.raises(ConnectionRefusedError):
		socket.create_connection(("127.0.0.2", context.port), timeout=5)


@then("aucun certificat n'a été généré")
def no_generated_certificate(context: Context) -> None:
	assert not certificate.default(context.state).certificate.exists()


@then(parsers.parse("son journal dit que l'intranet est sur « {address} », pour ce poste seulement"))
def journal_local(context: Context, address: str) -> None:
	context.journal = intranet_launch.stop(context.process)
	assert f"{address}:{context.port}/, pour ce poste seulement" in context.journal, context.journal


@when(parsers.parse("une requête en clair vient pour l'hôte « {host} »"), target_fixture="plain_answer")
def plain_request(host: str) -> Answer:
	async def welcomes(_request: Request) -> Response:
		return Response(200)

	headers = {"host": host}
	if host == "aucun":
		headers = {"host": ""}
	return call(App({("GET", "/"): welcomes}), "GET", "/", headers=headers, scheme="http")


@then(parsers.parse("l'intranet répond {status:d}"))
def plain_status(plain_answer: Answer, status: int) -> None:
	assert plain_answer.status == status, plain_answer


@then("la réponse ne nomme pas son serveur")
def no_server(context: Context) -> None:
	assert context.response is not None
	assert context.response.getheader("server") is None


@when("Machin webserver reçoit SIGTERM")
def terminate(context: Context) -> None:
	assert context.process is not None
	context.process.send_signal(signal.SIGTERM)


@then(parsers.parse("Machin webserver s'arrête avec le code {code:d}"))
def stopped(context: Context, code: int) -> None:
	assert context.process is not None
	output, _error = context.process.communicate(timeout=STARTUP)
	context.journal = output
	assert context.process.returncode == code, output


@then(parsers.parse("son journal dit « {text} »"))
def journal_says(context: Context, text: str) -> None:
	assert text in context.journal, context.journal


@then("son PID est noté dans son répertoire d'état")
def pid_recorded(context: Context) -> None:
	assert context.process is not None
	assert process.running_pid(context.state) == context.process.pid


@then("son PID n'est plus noté")
def pid_removed(context: Context) -> None:
	assert not (context.state / process.PID_FILE).exists()


# ─── Mode test (https://github.com/dascritch/machincast/issues/549) ───


@given("un poste sans le service de diffusion, le répertoire d'exécution du compte dans un répertoire temporaire")
def without_service(context: Context, monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setenv("XDG_RUNTIME_DIR", str(context.directory / "run"))
	monkeypatch.setenv(service.RUNTIME_ENVIRONMENT, str(context.directory / "absent" / "machincast"))
	monkeypatch.setenv(service.INTRANET_RUNTIME_ENVIRONMENT, str(context.directory / "absent" / "intranet"))


@when("je charge la configuration de test, sans section [player]")
def without_player(context: Context) -> None:
	kept = []
	skipping = False
	for line in sample_configuration_path().read_text(encoding="utf-8").splitlines():
		if line.startswith("["):
			skipping = line.strip() == "[player]"
		if not skipping:
			kept.append(line)
	path = context.directory / "machincast.toml"
	path.write_text("\n".join(kept) + "\n", encoding="utf-8")
	context.configuration = load(path)


@then(parsers.parse("la socket de l'intranet est « {intranet} », à côté de la socket d'état « {state} »"))
def sockets_side_by_side(context: Context, intranet: str, state: str) -> None:
	assert context.configuration is not None
	player = context.configuration.player
	assert player.state_socket == context.directory / "run" / "machincast" / state
	assert player.intranet_socket == player.state_socket.with_name(intranet)


@then("un Machin player qui diffuse sur ces sockets donne son état à Machin webserver, par la socket de l'intranet")
def shared_state(context: Context) -> None:
	assert context.configuration is not None
	player = context.configuration.player
	sockets = StateSocket(player.state_socket, player.intranet_socket)
	sockets.open_()
	try:
		sockets.publish(contract.State(status=contract.STATUS_PLAYING))
		assert live.read_state(player.intranet_socket).status == contract.STATUS_PLAYING
	finally:
		sockets.shut_down()


# ─── Le PID de Machin webserver (https://github.com/dascritch/machincast/issues/550) ───


@then(parsers.re(r"des arguments « (?P<given>[^»]+) » (?P<verdict>sont|ne sont pas) ceux de Machin webserver"))
def recognised(given: str, verdict: str) -> None:
	assert process.runs_intranet(given.split()) is (verdict == "sont")


@given("un Machin webserver qui tourne, son PID noté", target_fixture="hand")
def hand_intranet(context: Context) -> Iterator[subprocess.Popen[bytes]]:
	script = context.directory / process.EXECUTABLE
	script.write_text("import time\nwhile True:\n\ttime.sleep(1)\n", encoding="utf-8")
	launched = subprocess.Popen([sys.executable, str(script)])
	deadline = time.monotonic() + STARTUP
	while (not process.arguments(launched.pid)) and (time.monotonic() < deadline):
		time.sleep(0.01)
	(context.directory / process.PID_FILE).write_text(f"{launched.pid}\n", encoding="utf-8")
	assert process.running_pid(context.directory) == launched.pid
	yield launched
	launched.kill()
	launched.wait()


@when("l'interface le cherche sous un autre compte", target_fixture="found")
def other_account(context: Context, monkeypatch: pytest.MonkeyPatch) -> int | None:
	other = os.getuid() + 1
	monkeypatch.setattr(process.os, "getuid", lambda: other)
	return process.running_pid(context.directory)


@then("elle ne le trouve pas")
def not_found(found: int | None) -> None:
	assert found is None


@given(parsers.parse("une page « {path} » de l'intranet qui plante sur « {message} »"), target_fixture="failing")
def failing_page(path: str, message: str) -> App:
	"""https://github.com/dascritch/machincast/issues/574"""

	async def fails(_request: Request) -> Response:
		raise RuntimeError(message)

	return App({("GET", path): fails})


@when(parsers.parse("je demande la page « {path} », le journal de Machin webserver configuré"), target_fixture="failed")
def ask_failing(
	failing: App, path: str, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> tuple[Answer, str]:
	monkeypatch.setenv(log.ENVIRONMENT, str(tmp_path / "sans-logs"))
	capsys.readouterr()
	log.configure("Machin_webserver")
	answer = call(failing, "GET", path)
	return answer, capsys.readouterr().err


@then(parsers.parse("la réponse est {status:d}, « {text} »"))
def failed_answer(failed: tuple[Answer, str], status: int, text: str) -> None:
	answer, _err = failed
	assert (answer.status, answer.text().strip()) == (status, text), answer


@then(parsers.parse("la sortie d'erreur dit « {first} », puis le traceback de « {last} »"))
def failed_journal(failed: tuple[Answer, str], first: str, last: str) -> None:
	lines = failed[1].splitlines()
	assert without_timestamp(f"{lines[0]}\n") == f"[horodatage] {first}\n", lines
	assert lines[1] == "Traceback (most recent call last):", lines
	assert lines[-1] == last, lines
