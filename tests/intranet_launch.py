"""Machin webserver et nginx lancés pour de vrai, dans un répertoire temporaire
(https://github.com/dascritch/machincast/issues/1183)."""

import http.client
import json
import os
import re
import signal
import socket
import subprocess
import sys
import time
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, field
from pathlib import Path

import pytest

from machincast import service
from machincast.configuration import Configuration, Intranet
from machincast.webserver import certificate
from tests.database_fixtures import sample_configuration_path

EXECUTABLE = Path(sys.executable).with_name("Machin_webserver")
STARTUP = 20.0

type Launched = subprocess.Popen[str]


@dataclass
class Context:
	directory: Path
	configuration: Configuration | None = None
	error: str = ""
	generated: list[bool] = field(default_factory=list)
	pair: certificate.Pair | None = None
	process: Launched | None = None
	front: Launched | None = None
	"""nginx, devant Machin webserver."""
	port: int = 0
	response: http.client.HTTPResponse | None = None
	body: bytes = b""
	journal: str = ""
	settings: Intranet | None = None

	@property
	def state(self) -> Path:
		"""Le répertoire d'état que systemd donne à l'unité."""
		return self.directory / "etat"

	@property
	def web(self) -> Path:
		"""Le répertoire de la socket entre nginx et Machin webserver."""
		return self.directory / "web"

	@property
	def sockets(self) -> tuple[Path, Path]:
		"""La socket pour le nginx de MachinCast, et celle pour le nginx du poste."""
		return self.web / service.WEB_SOCKET, service.system_web_runtime(self.web) / service.WEB_SOCKET


@pytest.fixture
def context(tmp_path: Path) -> Iterator[Context]:
	found = Context(tmp_path)
	for path in found.sockets:
		path.parent.mkdir()
	yield found
	for launched in (found.front, found.process):
		if (launched is not None) and (launched.poll() is None):
			# Pas SIGKILL : les processus que nginx a lancés lui survivraient.
			stop(launched)


def marks(text: str) -> list[str]:
	return re.findall(r"« ([^»]*) »", text)


def write_configuration(context: Context, section: str, plugins: Sequence[str] = ("api", "web_space")) -> Path:
	"""Avec les plugins que l'intranet demande (https://github.com/dascritch/machincast/issues/999), ou d'autres."""
	path = context.directory / "machincast.toml"
	text = sample_configuration_path().read_text(encoding="utf-8")
	path.write_text(f"{text}\n[plugins]\nenabled = {json.dumps(plugins)}\n{section}", encoding="utf-8")
	return path


def free_port() -> int:
	with socket.socket() as probe:
		probe.bind(("127.0.0.1", 0))
		return int(probe.getsockname()[1])


def launch(context: Context, command: list[str], **environment: str) -> Launched:
	return subprocess.Popen(
		command,
		stdout=subprocess.PIPE,
		stderr=subprocess.STDOUT,
		text=True,
		env={
			**os.environ,
			"STATE_DIRECTORY": str(context.state),
			service.WEB_RUNTIME_ENVIRONMENT: str(context.web),
			**environment,
		},
	)


def wait_until(launched: Launched, answers: Callable[[], socket.socket]) -> None:
	"""Attend qu'une connexion aboutisse ; échoue si le programme s'arrête avant."""
	deadline = time.monotonic() + STARTUP
	while time.monotonic() < deadline:
		assert launched.poll() is None, launched.communicate()[0]
		try:
			answers().close()
		except OSError:
			time.sleep(0.1)
		else:
			return
	raise AssertionError("aucune réponse")


def to_port(context: Context) -> socket.socket:
	return socket.create_connection(("127.0.0.1", context.port), timeout=5)


def to_webserver(context: Context) -> socket.socket:
	"""Comme nginx, par la socket de Machin webserver, pour l'un ou l'autre."""
	own, system = context.sockets
	connection = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
	connection.settimeout(5)
	path = own
	if system.exists():
		path = system
	try:
		connection.connect(str(path))
	except OSError:
		connection.close()
		raise
	return connection


def ask(
	context: Context,
	connected: socket.socket,
	method: str,
	path: str,
	headers: dict[str, str],
	body: bytes = b"",
) -> None:
	"""Une requête sur une connexion ouverte ; la réponse reste dans context."""
	connection = http.client.HTTPConnection("127.0.0.1", context.port)
	connection.sock = connected
	connection.request(method, path, body=body, headers=headers)
	context.response = connection.getresponse()
	context.body = context.response.read()
	connection.close()


def stop(launched: Launched | None) -> str:
	"""Arrête le programme ; tout ce qu'il a écrit."""
	assert launched is not None
	if launched.poll() is None:
		launched.send_signal(signal.SIGTERM)
	return launched.communicate(timeout=STARTUP)[0]
