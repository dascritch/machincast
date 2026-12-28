"""Scénarios du plugin « push_samba » (https://github.com/dascritch/machincast/issues/680). La fenêtre, les publications et les
envois sont ceux de « push », dont les étapes servent ici (push_steps).

Le mode d'envoi joue sur un partage en mémoire. L'adaptateur parle à un serveur Samba lancé sur 127.0.0.1, dans le
répertoire du scénario, là où Samba est installé et où le compte peut le lancer.
"""

import dataclasses
import os
import shutil
import signal
import socket
import subprocess
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest
from machincast_push import model
from machincast_push.api import Refused
from machincast_push.model import Destination
from machincast_push.rendering import Rendered
from machincast_push.transport import POINT, Outcome
from machincast_push_samba.share import Place, Share
from machincast_push_samba.smb_share import SmbShare
from machincast_push_samba.transport import Samba, place_of
from push_steps import Context, eventually, free_port, save_parameter
from pytest_bdd import given, parsers, scenarios, then, when

from conftest import PLUGIN

scenarios(str(PLUGIN / "tests" / "features" / "push_samba.feature"))


@dataclass
class InMemoryShare(Share):
	host: str
	share: str
	username: str
	password: str
	files: dict[str, bytes] = field(default_factory=dict)

	def deposit(self, place: Place, files: Mapping[str, bytes]) -> None:
		if not place.path.startswith(f"\\\\{self.host}\\{self.share}"):
			raise Refused("partage introuvable")
		if (place.username, place.password) != (self.username, self.password):
			raise Refused("compte refusé")
		for name, content in files.items():
			self.files[f"{place.path}\\{name}"] = content


@dataclass
class Bench:
	share: InMemoryShare
	transport: Samba
	destination: Destination | None = None
	outcome: Outcome | None = None

	def chosen(self) -> Destination:
		assert self.destination is not None
		return self.destination


@given(
	parsers.parse("un partage « {share} » du serveur « {host} », au compte « {name} » de mot de passe « {password} »"),
	target_fixture="bench",
)
def shared(context: Context, share: str, host: str, name: str, password: str) -> Bench:
	found = InMemoryShare(host, share, name, password)
	transport = Samba(found)
	context.points.subscribe("push_samba", POINT, lambda _data: transport)
	return Bench(found, transport)


@given(parsers.re(r"la destination « (?P<name>[^»]+) », à l'adresse « (?P<url>[^»]+) »$"))
def share_destination(context: Context, bench: Bench, name: str, url: str) -> None:
	secrets = {"samba": {"password": bench.share.password}}
	own = {"username": bench.share.username}
	bench.destination = Destination(
		name, transport="samba", url=url, attempts=1, delay=0.0, settings={"samba": own}, secrets=secrets
	)
	save_parameter(context, model.DESTINATIONS, name, model.destination_public(bench.destination), secrets)


@when(parsers.parse("la destination reçoit « {filename} »"))
def receives(bench: Bench, filename: str) -> None:
	bench.outcome = bench.transport.attempt(bench.chosen(), (Rendered(filename, "application/xml", b"<x/>"),))


@then(parsers.parse("l'envoi échoue, en disant « {reason} »"))
def fails(bench: Bench, reason: str) -> None:
	assert bench.outcome is not None
	assert (bench.outcome.success, reason in bench.outcome.reason) == (False, True), bench.outcome


@then(parsers.parse("le partage a bientôt « {path} » : « {text} »"))
def deposited(bench: Bench, path: str, text: str) -> None:
	eventually(lambda: bench.share.files.get(path) == text.encode(), f"{bench.share.files}")


@then(parsers.parse("elle dépose sur le port {port:d}, dans « {path} »"))
def address(bench: Bench, port: int, path: str) -> None:
	found = place_of(bench.chosen())
	assert (found.port, found.path) == (port, path)


@then(parsers.parse("un document « {name} » est refusé : « {reason} »"))
def refused_name(bench: Bench, name: str, reason: str) -> None:
	refusal = bench.transport.refusal(bench.chosen(), name)
	if refusal == "":
		refusal = bench.transport.attempt(bench.chosen(), (Rendered(name, "", b""),)).reason
	assert (refusal, bench.share.files) == (reason, {})


# ─── Un vrai serveur ───────────────────────────────────────

SETTINGS = """[global]
	smb ports = {port}
	interfaces = 127.0.0.1
	bind interfaces only = yes
	private dir = {root}
	lock directory = {root}
	state directory = {root}
	cache directory = {root}
	pid directory = {root}
	ncalrpc dir = {root}/ncalrpc
	log file = {root}/log
	disable netbios = yes
[antenne]
	path = {directory}
	read only = no
	force user = root
"""


@dataclass
class Real:
	directory: Path
	place: Place
	refusal: Refused | None = None


@pytest.fixture
def samba(tmp_path: Path) -> Iterator[Real]:
	"""Un compte du poste, « nobody », sert de compte Samba, sous le nom « radio »."""
	if (shutil.which("smbd") is None) or (os.geteuid() != 0):
		pytest.skip("Samba manquant, ou pas root : apt install samba")
	root, directory = tmp_path / "samba", tmp_path / "partage"
	root.mkdir()
	directory.mkdir()
	port = free_port()
	settings = root / "smb.conf"
	(root / "comptes").write_text("nobody = radio\n", encoding="utf-8")
	text = SETTINGS.format(port=port, root=root, directory=directory)
	settings.write_text(text.replace("[antenne]", f"\tusername map = {root}/comptes\n[antenne]"), encoding="utf-8")
	command = ["smbpasswd", "-c", str(settings), "-a", "-s", "nobody"]
	subprocess.run(command, input=b"secret\nsecret\n", check=True, capture_output=True, timeout=10)
	# Son propre groupe de processus : smbd en lance d'autres, à arrêter avec lui.
	process = subprocess.Popen(
		["smbd", "-s", str(settings), "-F", "--no-process-group"],
		stdout=subprocess.DEVNULL,
		stderr=subprocess.DEVNULL,
		start_new_session=True,
	)
	eventually(lambda: _listens(port), "smbd n'écoute pas")
	yield Real(directory, Place("127.0.0.1", r"\\127.0.0.1\antenne", port, "radio", "secret"))
	os.killpg(process.pid, signal.SIGKILL)
	process.wait(10)


def _listens(port: int) -> bool:
	with socket.socket() as probe:
		return probe.connect_ex(("127.0.0.1", port)) == 0


@given("un vrai serveur Samba, sur ce poste")
def real_server(samba: Real) -> None:
	return


OBSTACLES: dict[str, dict[str, Any]] = {
	"un mauvais mot de passe": {"password": "faux"},
	"un répertoire qui n'existe pas": {"path": r"\\127.0.0.1\antenne\ailleurs"},
	"un partage qui n'existe pas": {"path": r"\\127.0.0.1\ailleurs"},
	"un mauvais port": {"port": 1},
}


@given(parsers.re("(?P<obstacle>" + "|".join(OBSTACLES) + ")$"))
def obstacle(samba: Real, obstacle: str) -> None:
	samba.place = dataclasses.replace(samba.place, **OBSTACLES[obstacle])


@when(parsers.parse("j'y dépose « {name} » : « {text} »"))
def deposits(samba: Real, name: str, text: str) -> None:
	try:
		SmbShare().deposit(samba.place, {name: text.encode()})
	except Refused as error:
		samba.refusal = error


@then(parsers.parse("son partage ne contient que « {name} » : « {text} »"))
def only(samba: Real, name: str, text: str) -> None:
	assert samba.refusal is None, samba.refusal
	assert {path.name: path.read_text() for path in samba.directory.iterdir()} == {name: text}


@then(parsers.parse("le dépôt est refusé, en disant « {reason} »"))
def refused(samba: Real, reason: str) -> None:
	assert (samba.refusal is not None) and (reason in str(samba.refusal)), samba.refusal
	assert list(samba.directory.iterdir()) == []
