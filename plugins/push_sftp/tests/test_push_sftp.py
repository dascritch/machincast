"""Scénarios du plugin « push_sftp » (https://github.com/dascritch/machincast/issues/679). La fenêtre, les publications et les
envois sont ceux de « push », dont les étapes servent ici (push_steps).

Le mode d'envoi joue sur un serveur en mémoire. L'adaptateur, lui, parle à un serveur asyncssh lancé dans le processus, sur
127.0.0.1, dans le répertoire du scénario.
"""

import asyncio
import dataclasses
import threading
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import asyncssh
import pytest
from machincast_push import model
from machincast_push.api import Refused
from machincast_push.model import Destination
from machincast_push.rendering import Rendered
from machincast_push.transport import POINT, Outcome
from machincast_push_sftp import keys
from machincast_push_sftp.asyncssh_server import AsyncsshServer
from machincast_push_sftp.panel import SftpPanel
from machincast_push_sftp.server import Account, Server, UnknownServer
from machincast_push_sftp.transport import Sftp, account_of
from push_steps import Context, eventually, free_port, save_parameter, stored_parameter, window
from PySide6.QtGui import QGuiApplication
from pytest_bdd import given, parsers, scenarios, then, when

from conftest import PLUGIN

scenarios(str(PLUGIN / "tests" / "features" / "push_sftp.feature"))

WAITING = 5.0


@dataclass
class InMemoryServer(Server):
	"""Un serveur, son empreinte, son compte et ses fichiers."""

	host: str
	fingerprint: str
	username: str
	password: str
	files: dict[str, bytes] = field(default_factory=dict)
	passwords_seen: list[str] = field(default_factory=list)

	def deposit(self, account: Account, files: Mapping[str, bytes]) -> None:
		if account.host != self.host:
			raise Refused("introuvable")
		if self.fingerprint not in account.fingerprint.split():
			raise UnknownServer(self.fingerprint)
		self.passwords_seen.append(account.password)
		if (account.username, account.password) != (self.username, self.password):
			raise Refused("compte refusé")
		for name, content in files.items():
			self.files[f"{account.directory}/{name}"] = content


@dataclass
class Bench:
	server: InMemoryServer
	transport: Sftp
	destination: Destination | None = None
	outcome: Outcome | None = None

	def chosen(self) -> Destination:
		assert self.destination is not None
		return self.destination


@given(
	parsers.parse(
		"un serveur « {host} », d'empreinte « {fingerprint} », au compte « {name} » de mot de passe « {password} »"
	),
	target_fixture="bench",
)
def server(context: Context, host: str, fingerprint: str, name: str, password: str) -> Bench:
	found = InMemoryServer(host, fingerprint, name, password)
	transport = Sftp(found)
	context.points.subscribe("push_sftp", POINT, lambda _data: transport)
	return Bench(found, transport)


@given(
	parsers.re(
		r"la destination « (?P<name>[^»]+) », à l'adresse « (?P<url>[^»]+) »,"
		r" (?:sans empreinte|d'empreinte « (?P<fingerprint>[^»]+) »)$"
	)
)
def sftp_destination(context: Context, bench: Bench, name: str, url: str, fingerprint: str | None) -> None:
	own = {"username": bench.server.username, "fingerprint": (fingerprint) or ("")}
	secrets = {"sftp": {"password": bench.server.password}}
	bench.destination = Destination(
		name, transport="sftp", url=url, attempts=1, delay=0.0, settings={"sftp": own}, secrets=secrets
	)
	save_parameter(context, model.DESTINATIONS, name, model.destination_public(bench.destination), secrets)


@when(parsers.parse("la destination reçoit « {filename} »"))
def receives(bench: Bench, filename: str) -> None:
	bench.outcome = bench.transport.attempt(bench.chosen(), (Rendered(filename, "application/xml", b"<x/>"),))


@then(parsers.parse("l'envoi échoue, en disant « {reason} »"))
def fails(bench: Bench, reason: str) -> None:
	assert bench.outcome is not None
	assert (bench.outcome.success, reason in bench.outcome.reason) == (False, True), bench.outcome


@then(parsers.parse("le serveur a bientôt « {path} » : « {text} »"))
def deposited(bench: Bench, path: str, text: str) -> None:
	eventually(lambda: bench.server.files.get(path) == text.encode(), f"{bench.server.files}")


@then("le serveur n'a vu aucun mot de passe")
def no_password_seen(bench: Bench) -> None:
	assert bench.server.passwords_seen == []


@then(parsers.parse("elle dépose sur le port {port:d}, dans « {directory} »"))
def address(bench: Bench, port: int, directory: str) -> None:
	found = account_of(bench.chosen())
	assert (found.host, found.port, found.directory) == (bench.server.host, port, directory)


@then(parsers.parse("un document « {name} » est refusé : « {reason} »"))
def refused_name(bench: Bench, name: str, reason: str) -> None:
	refusal = bench.transport.refusal(bench.chosen(), name)
	if refusal == "":
		refusal = bench.transport.attempt(bench.chosen(), (Rendered(name, "", b""),)).reason
	assert (refusal, bench.server.files) == (reason, {})


def _panel(context: Context) -> SftpPanel:
	found = window(context).destinations.panels["sftp"]
	assert isinstance(found, SftpPanel)
	return found


@then("la clé publique se montre, et se copie")
def public_key(context: Context) -> None:
	panel = _panel(context)
	assert panel.public_key.startswith("ssh-ed25519 ")
	assert (panel.note.isHidden(), panel.public_key in panel.note.text()) == (False, True)
	panel.copy.click()
	assert QGuiApplication.clipboard().text() == panel.public_key


@then(parsers.parse("la clé privée est dans les secrets de « {name} », et va avec la clé publique montrée"))
def private_key(context: Context, name: str) -> None:
	found = stored_parameter(context, model.DESTINATIONS, name)
	private = found.secret["sftp"]["private_key"]
	shown = found.public["sftp"]["public_key"]
	assert private not in str(found.public)
	assert asyncssh.import_private_key(private).export_public_key().decode().split()[1] == shown.split()[1]
	assert _panel(context).public_key == shown


# ─── Un vrai serveur ───────────────────────────────────────


class _Doorman(asyncssh.SSHServer):
	def __init__(self, allowed: str) -> None:
		self.allowed = allowed
		"""La clé publique permise ; vide, le mot de passe."""

	def begin_auth(self, username: str) -> bool:
		return True

	def password_auth_supported(self) -> bool:
		return self.allowed == ""

	def validate_password(self, username: str, password: str) -> bool:
		return (username, password) == ("radio", "secret")

	def public_key_auth_supported(self) -> bool:
		return self.allowed != ""

	def validate_public_key(self, username: str, key: asyncssh.SSHKey) -> bool:
		return key.export_public_key().decode().split()[1] == self.allowed.split()[1]


class _OldSftp(asyncssh.SFTPServer):
	"""Un serveur sans posix-rename@openssh.com."""

	def posix_rename(self, oldpath: bytes, newpath: bytes) -> None:
		raise asyncssh.SFTPOpUnsupported("posix-rename")


class Neighbour:
	"""Un serveur SFTP, dans son fil, qui ne montre que son répertoire."""

	def __init__(self, directory: Path, *, old: bool = False, public_key: str = "") -> None:
		self.directory = directory
		self.kind = asyncssh.SFTPServer
		if old:
			self.kind = _OldSftp
		self.public_key = public_key
		self.port = free_port()
		self.key = asyncssh.generate_private_key("ssh-ed25519")
		self.loop = asyncio.new_event_loop()
		self.ready = threading.Event()
		self.thread = threading.Thread(target=self._run, daemon=True)
		self.thread.start()
		assert self.ready.wait(WAITING)

	def _run(self) -> None:
		asyncio.set_event_loop(self.loop)

		def sftp(channel: Any) -> asyncssh.SFTPServer:
			return self.kind(channel, chroot=str(self.directory).encode())

		listening = asyncssh.listen(
			"127.0.0.1",
			self.port,
			server_host_keys=[self.key],
			server_factory=lambda: _Doorman(self.public_key),
			sftp_factory=sftp,
		)
		self.acceptor = self.loop.run_until_complete(listening)
		self.ready.set()
		self.loop.run_forever()

	def stop(self) -> None:
		async def close() -> None:
			self.acceptor.close()
			await self.acceptor.wait_closed()

		if self.thread.is_alive():
			asyncio.run_coroutine_threadsafe(close(), self.loop).result(WAITING)
			self.loop.call_soon_threadsafe(self.loop.stop)
			self.thread.join(WAITING)


@dataclass
class Real:
	neighbour: Neighbour
	account: Account
	refusal: Refused | None = None


@pytest.fixture
def neighbours() -> Iterator[list[Neighbour]]:
	found: list[Neighbour] = []
	yield found
	for one in found:
		one.stop()


@given(
	parsers.re(
		r"un vrai serveur SFTP, sur ce poste(?P<old>, sans l'extension d'OpenSSH)?(?P<key>, qui n'accepte qu'une clé générée)?$"
	),
	target_fixture="real",
)
def real_server(tmp_path: Path, neighbours: list[Neighbour], old: str | None, key: str | None) -> Real:
	directory = tmp_path / "chez le partenaire"
	directory.mkdir()
	pair = keys.new_pair()
	public, password, private = "", "secret", ""
	if key is not None:
		public, password, private = pair.public, "", pair.private
	neighbour = Neighbour(directory, old=old is not None, public_key=public)
	neighbours.append(neighbour)
	account = Account("127.0.0.1", "radio", ".", neighbour.port, password, private, neighbour.key.get_fingerprint())
	return Real(neighbour, account)


OBSTACLES: dict[str, dict[str, Any]] = {
	"un mauvais mot de passe": {"password": "faux"},
	"un répertoire qui n'existe pas": {"directory": "ailleurs"},
	"une clé privée illisible": {"private_key": "rien"},
	"une empreinte inconnue": {"fingerprint": ""},
	"un serveur arrêté": {},
}


@given(parsers.re("(?P<obstacle>" + "|".join(OBSTACLES) + ")$"))
def obstacle(real: Real, obstacle: str) -> None:
	real.account = dataclasses.replace(real.account, **OBSTACLES[obstacle])
	if obstacle == "un serveur arrêté":
		real.neighbour.stop()


@when(parsers.parse("j'y dépose « {name} » : « {text} »"))
def deposits(real: Real, name: str, text: str) -> None:
	try:
		AsyncsshServer().deposit(real.account, {name: text.encode()})
	except Refused as error:
		real.refusal = error


@then(parsers.parse("son répertoire ne contient que « {name} » : « {text} »"))
def only(real: Real, name: str, text: str) -> None:
	assert real.refusal is None, real.refusal
	assert {path.name: path.read_text() for path in real.neighbour.directory.iterdir()} == {name: text}


@then(parsers.parse("le dépôt est refusé, en disant « {reason} »"))
def refused(real: Real, reason: str) -> None:
	assert (real.refusal is not None) and (reason in str(real.refusal)), real.refusal
	assert list(real.neighbour.directory.iterdir()) == []
