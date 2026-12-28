"""Scénarios du serveur intranet, de sa configuration et de son certificat
(https://github.com/dascritch/machincast/issues/538)."""

import asyncio
import http.client
import logging
import os
import re
import signal
import socket
import ssl
import subprocess
import sys
import time
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from machincast import log, service
from machincast.configuration import Configuration, Intranet, InvalidConfiguration, load
from machincast.player.state import StateSocket
from machincast.shared.protocol import player_pb2 as contract
from machincast.webserver import __main__ as server
from machincast.webserver import certificate, live, network, process
from machincast.webserver.app import Intranet as App
from machincast.webserver.app import Request, Response
from tests.asgi_client import Answer, call
from tests.database_fixtures import sample_configuration_path
from tests.timestamp import without_timestamp

scenarios("intranet_server.feature")

NAME_MARKS = r"« ([^»]*) »"
EXECUTABLE = Path(sys.executable).with_name("Machin_webserver")
STARTUP = 20.0


@dataclass
class Context:
	directory: Path
	configuration: Configuration | None = None
	error: str = ""
	generated: list[bool] = field(default_factory=list)
	pair: certificate.Pair | None = None
	process: subprocess.Popen[str] | None = None
	port: int = 0
	response: http.client.HTTPResponse | None = None
	body: bytes = b""
	journal: str = ""
	settings: Intranet | None = None


@pytest.fixture
def context(tmp_path: Path) -> Iterator[Context]:
	found = Context(tmp_path)
	yield found
	if (found.process is not None) and (found.process.poll() is None):
		found.process.kill()
		found.process.wait()


def _marks(text: str) -> list[str]:
	return re.findall(NAME_MARKS, text)


def _write(context: Context, section: str) -> Path:
	path = context.directory / "machincast.toml"
	text = sample_configuration_path().read_text(encoding="utf-8")
	path.write_text(f"{text}\n{section}", encoding="utf-8")
	return path


# ─── Configuration ─────────────────────────────────────────


@when("je charge la configuration de test, sans section [intranet]")
def load_without(context: Context) -> None:
	context.configuration = load(_write(context, ""))


@when(parsers.parse("je charge la configuration de test, avec dans [intranet] : {values}"))
def load_with(context: Context, values: str) -> None:
	lines = []
	for value in values.split(", "):
		lines.append(value)
	path = _write(context, "[intranet]\n" + "\n".join(lines) + "\n")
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


# ─── Certificat ────────────────────────────────────────────


@when(
	parsers.re(r"le certificat de l'intranet est assuré pour les noms (?P<names>.+) et les adresses (?P<addresses>.+)")
)
def ensure(context: Context, names: str, addresses: str) -> None:
	context.pair = certificate.default(context.directory / "etat")
	context.generated.append(certificate.ensure(context.pair, _marks(names), _marks(addresses)))


@then("un certificat a été généré")
def generated_one(context: Context) -> None:
	assert context.generated == [True]


@then("un seul certificat a été généré")
def generated_once(context: Context) -> None:
	assert context.generated == [True, False]


@then("deux certificats ont été générés")
def generated_twice(context: Context) -> None:
	assert context.generated == [True, True]


def _text(context: Context) -> str:
	assert context.pair is not None
	return subprocess.run(
		["openssl", "x509", "-in", str(context.pair.certificate), "-noout", "-text"],
		capture_output=True,
		text=True,
		check=True,
	).stdout


@then(parsers.re(r"le certificat nomme (?P<entries>.+)"))
def names_listed(context: Context, entries: str) -> None:
	text = _text(context)
	for entry in _marks(entries):
		assert entry in text, (entry, text)


@then("le certificat est un certificat de serveur, auto-signé, valable 825 jours")
def server_certificate(context: Context) -> None:
	text = _text(context)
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
	path = _write(context, '[intranet]\nenabled = true\ncertificate = "donne/cert.pem"\nkey = "donne/cle.pem"\n')
	given_pair = certificate.Pair(context.directory / "donne" / "cert.pem", context.directory / "donne" / "cle.pem")
	certificate.generate(given_pair, ["ailleurs"], ["192.0.2.1"])
	context.configuration = load(path)
	context.pair = given_pair


@when("Machin webserver choisit son certificat")
def choose(context: Context, monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setenv("STATE_DIRECTORY", str(context.directory / "etat"))
	before = context.pair.certificate.read_bytes()  # type: ignore[union-attr]
	assert context.configuration is not None
	chosen = server.pair(context.configuration.intranet)
	assert context.pair is not None
	assert chosen == context.pair
	assert context.pair.certificate.read_bytes() == before


@then("il prend le certificat donné, sans en générer")
def none_generated(context: Context) -> None:
	assert not (context.directory / "etat").exists()


@given(parsers.re(r"le poste « (?P<name>[^»]+) », aux adresses (?P<addresses>.+)"))
def computer(monkeypatch: pytest.MonkeyPatch, name: str, addresses: str) -> None:
	found = [*_marks(addresses), network.LOOPBACK]
	monkeypatch.setattr(network, "addresses", lambda: found)
	monkeypatch.setattr(network, "names", lambda: [name, "localhost"])


@then(parsers.re(r"les adresses à donner pour « (?P<address>[^»]+) », port (?P<port>\d+), sont (?P<expected>.+)"))
def to_give(address: str, port: str, expected: str) -> None:
	assert network.to_give(address, int(port)) == _marks(expected)


# ─── Serveur ───────────────────────────────────────────────


def _free_port() -> int:
	with socket.socket() as probe:
		probe.bind(("127.0.0.1", 0))
		return int(probe.getsockname()[1])


@when(parsers.re(r"(?P<who>je|le service) lance Machin webserver avec l'intranet (?P<state>allumé|éteint)"))
def launch(context: Context, who: str, state: str) -> None:
	context.port = _free_port()
	enabled = "true"
	if state == "éteint":
		enabled = "false"
	# Sans le service, l'adresse d'écoute ne compte pas (https://github.com/dascritch/machincast/issues/1183).
	address = "0.0.0.0"
	options = []
	if who == "le service":
		address = "127.0.0.1"
		options = ["--service"]
	path = _write(context, f'[intranet]\nenabled = {enabled}\naddress = "{address}"\nport = {context.port}\n')
	environment = dict(os.environ, STATE_DIRECTORY=str(context.directory / "etat"))
	context.process = subprocess.Popen(
		[str(EXECUTABLE), "--config", str(path), *options],
		stdout=subprocess.PIPE,
		stderr=subprocess.STDOUT,
		text=True,
		env=environment,
	)
	if state == "éteint":
		return
	deadline = time.monotonic() + STARTUP
	while time.monotonic() < deadline:
		assert context.process.poll() is None, context.process.communicate()[0]
		try:
			with socket.create_connection(("127.0.0.1", context.port), timeout=0.5):
				return
		except OSError:
			time.sleep(0.1)
	raise AssertionError("Machin webserver n'écoute pas")


def _request(context: Context, method: str, path: str) -> None:
	secured = ssl.create_default_context(cafile=str(certificate.default(context.directory / "etat").certificate))
	secured.check_hostname = False
	connection = http.client.HTTPSConnection("127.0.0.1", context.port, context=secured, timeout=10)
	connection.request(method, path)
	context.response = connection.getresponse()
	context.body = context.response.read()
	connection.close()


@then(
	parsers.re(
		r"une requête HTTPS « (?P<method>[A-Z]+) (?P<path>[^»]+) » reçoit (?P<status>\d+)(?:, une page « (?P<title>[^»]+) »)?"
	)
)
def https_request(context: Context, method: str, path: str, status: str, title: str | None) -> None:
	_request(context, method, path)
	assert context.response is not None
	assert context.response.status == int(status), context.body
	if title is not None:
		assert title.encode() in context.body


@then(
	parsers.re(
		r"une requête HTTP « (?P<method>[A-Z]+) (?P<path>[^»]+) »(?: pour l'hôte « (?P<host>[^»]+) »)?"
		r" reçoit (?P<status>\d+)(?:, une page « (?P<title>[^»]+) »)?"
	)
)
def http_request(context: Context, method: str, path: str, host: str | None, status: str, title: str | None) -> None:
	"""https://github.com/dascritch/machincast/issues/1183"""
	connection = http.client.HTTPConnection("127.0.0.1", context.port, timeout=10)
	connection.request(method, path, headers={"Host": f"{(host) or ('127.0.0.1')}:{context.port}"})
	context.response = connection.getresponse()
	context.body = context.response.read()
	connection.close()
	assert context.response.status == int(status), context.body
	assert ((title) or ("")).encode() in context.body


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
	assert not certificate.default(context.directory / "etat").certificate.exists()


@then(parsers.parse("son journal dit que l'intranet est sur « {address} », pour ce poste seulement"))
def journal_local(context: Context, address: str) -> None:
	_stop(context)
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


@then("la réponse a les en-têtes :")
def headers(context: Context, datatable: list[list[str]]) -> None:
	assert context.response is not None
	for name, value in datatable[1:]:
		assert context.response.getheader(name.strip()) == value.strip(), name


@then("la réponse ne nomme pas son serveur")
def no_server(context: Context) -> None:
	assert context.response is not None
	assert context.response.getheader("server") is None


@then("une requête en HTTP clair ne reçoit aucune réponse HTTP")
def plain(context: Context) -> None:
	connection = http.client.HTTPConnection("127.0.0.1", context.port, timeout=5)
	with pytest.raises((http.client.HTTPException, OSError)):
		connection.request("GET", "/")
		connection.getresponse()
	connection.close()


def _stop(context: Context) -> int:
	assert context.process is not None
	if context.process.poll() is None:
		context.process.send_signal(signal.SIGTERM)
	output, _error = context.process.communicate(timeout=STARTUP)
	context.journal = output
	return context.process.returncode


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


@then("son journal donne l'adresse à donner et l'empreinte du certificat")
def journal_address(context: Context) -> None:
	_stop(context)
	assert f"https://127.0.0.1:{context.port}/" in context.journal, context.journal
	fingerprint = certificate.fingerprint(certificate.default(context.directory / "etat").certificate)
	assert fingerprint in context.journal, context.journal


@then("son PID est noté dans son répertoire d'état")
def pid_recorded(context: Context) -> None:
	assert context.process is not None
	assert process.running_pid(context.directory / "etat") == context.process.pid


@then("son PID n'est plus noté")
def pid_removed(context: Context) -> None:
	assert not (context.directory / "etat" / process.PID_FILE).exists()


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


@when(parsers.parse("la boucle de Machin webserver rencontre l'exception « {given} »"), target_fixture="loop_journal")
def loop_exception(caplog: pytest.LogCaptureFixture, given: str) -> list[str]:
	"""Comme asyncio pour une exception qu'un rappel n'a pas rattrapée (https://github.com/dascritch/machincast/issues/572)."""
	kind, _, message = given.partition(": ")
	error: Exception = RuntimeError(message)
	if kind == "SSLError":
		error = ssl.SSLError(1, message)
	loop = asyncio.new_event_loop()
	try:
		caplog.clear()
		with caplog.at_level(logging.ERROR, logger="asyncio"):
			server.exception_handler(
				loop, {"message": "Unhandled exception in client_connected_cb", "exception": error}
			)
	finally:
		loop.close()
	journal = []
	for record in caplog.records:
		journal.append(record.getMessage())
	return journal


@then(parsers.re(r"le journal de la boucle (?P<verdict>ne dit rien|dit l'exception)"))
def loop_journal_says(loop_journal: list[str], verdict: str) -> None:
	assert (loop_journal == []) == (verdict == "ne dit rien"), loop_journal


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
