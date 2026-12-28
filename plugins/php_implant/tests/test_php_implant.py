"""Scénarios du plugin « php_implant » (https://github.com/dascritch/machincast/issues/665,
https://github.com/dascritch/machincast/issues/1138).

La fenêtre, les publications et les envois sont ceux de « push », dont les étapes servent ici (push_steps). Le script PHP
est servi par le serveur intégré de PHP, sur 127.0.0.1.
"""

import base64
import hashlib
import re
import shutil
import socket
import subprocess
import time
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import machincast_php_implant
import pytest
from machincast_php_implant import implant
from machincast_php_implant.panel import ImplantPanel
from machincast_php_implant.transport import IMPLANT_TOKEN, PRIVATE_KEY, Generated, ImplantTransport
from machincast_push import model
from machincast_push.http_transport import post
from machincast_push.model import Destination
from machincast_push.transport import Outcome
from push_steps import (
	Context,
	configuration_test,
	eventually,
	free_port,
	is_trial,
	save_parameter,
	stored_parameter,
	window,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from pytest_bdd import given, parsers, scenarios, then, when

from conftest import PLUGIN
from machincast import plugins
from machincast.plugins.manifest import read

scenarios(str(PLUGIN / "tests" / "features" / "php_implant.feature"))


@dataclass
class Site:
	"""Le site où se pose l'implant."""

	directory: Path
	implanted: implant.Implant | None = None


@pytest.fixture
def site(tmp_path: Path) -> Site:
	directory = tmp_path / "site"
	directory.mkdir()
	return Site(directory)


def panel(context: Context) -> ImplantPanel:
	found = window(context).destinations.panels[ImplantTransport.name]
	assert isinstance(found, ImplantPanel)
	return found


def _version(outcome: Outcome) -> str | None:
	return outcome.answer.get(implant.VERSION_HEADER.lower())


@given("le plugin « php_implant » est chargé avec « push »")
def loaded(context: Context) -> None:
	binary = plugins.Context("0.9", "Machin_interface", configuration_test(), {}, {}, plugins.Live())
	machincast_php_implant.register(plugins.Plugin(read(PLUGIN), PLUGIN, binary, context.points))


@when("le plugin « php_implant » est désactivé")
def disabled(context: Context) -> None:
	"""Ce que fait Machin interface à la validation des paramètres du service (machincast.plugins.follow)."""
	context.points.forget("php_implant")


@then("le manifest du plugin « php_implant » demande « push »")
def requires_push() -> None:
	assert list(read(PLUGIN).requires.plugins) == ["push"]


@when(parsers.parse("je crée la destination « {name} », envoyée par l'implant PHP"))
def creates_implant_destination(context: Context, name: str) -> None:
	tab = window(context).destinations
	tab.create_destination(name)
	tab.transport.setCurrentIndex(tab.transport.findData(ImplantTransport.name))


WORDS = re.compile(r"^implant_machincast_\w{4}\.php$", re.ASCII)
TOKEN = re.compile(r"^\w{8}$", re.ASCII)


@pytest.fixture
def php_servers() -> Iterator[list[subprocess.Popen[bytes]]]:
	"""Les serveurs PHP intégrés des scénarios, arrêtés à leur fin."""
	if shutil.which("php") is None:
		pytest.skip("php manquant : apt install php-cli")
	servers: list[subprocess.Popen[bytes]] = []
	yield servers
	for server in servers:
		server.terminate()
		server.wait(timeout=10)


def _serve(php_servers: list[subprocess.Popen[bytes]], directory: Path) -> str:
	port = free_port()
	server = subprocess.Popen(
		["php", "-S", f"127.0.0.1:{port}", "-t", str(directory)],
		stdout=subprocess.DEVNULL,
		stderr=subprocess.DEVNULL,
	)
	php_servers.append(server)

	def listening() -> bool:
		with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
			return probe.connect_ex(("127.0.0.1", port)) == 0

	eventually(listening, "le serveur PHP n'écoute pas")
	return f"http://127.0.0.1:{port}"


@when("je génère l'implant PHP de la destination dans un répertoire")
def generates(context: Context, site: Site) -> None:
	found = panel(context).generate(site.directory)
	assert found is not None, window(context).result.text()


def _script(site: Site) -> Path:
	(found,) = list(site.directory.iterdir())
	return found


@then("le répertoire a un script « implant_machincast_XXXX.php », XXXX de 4 caractères \\w")
def script_named(site: Site) -> None:
	assert WORDS.match(_script(site).name), _script(site).name


@then(
	parsers.parse(
		"la destination « {name} » est enregistrée, envoyée par l'implant PHP, avec sa clé publique et le nom du script"
	)
)
def implant_saved(context: Context, site: Site, name: str) -> None:
	public = stored_parameter(context, model.DESTINATIONS, name).public
	assert (public["transport"], public["implant"]) == (ImplantTransport.name, _script(site).name)
	assert len(base64.b64decode(public["public_key"])) == 32


@then(
	parsers.parse(
		"la destination « {name} » a, chiffrés, une clé privée et un jeton de 8 caractères \\w, que le script ne"
		" contient pas"
	)
)
def implant_secrets(context: Context, site: Site, name: str) -> None:
	secret = stored_parameter(context, model.DESTINATIONS, name).secret
	text = _script(site).read_text(encoding="utf-8")
	assert len(base64.b64decode(secret[PRIVATE_KEY])) == 32
	assert TOKEN.match(secret[IMPLANT_TOKEN])
	assert secret[PRIVATE_KEY] not in text


@then("le script embarque la clé publique de la destination et son jeton")
def script_keys(context: Context, site: Site) -> None:
	stored = stored_parameter(context, model.DESTINATIONS, "site")
	text = _script(site).read_text(encoding="utf-8")
	assert f"'{stored.public['public_key']}'" in text
	assert f"'{stored.secret[IMPLANT_TOKEN]}'" in text


@given(
	parsers.re(
		r"la destination « (?P<name>[^»]+) » envoyée par un implant PHP(?P<old> de la version 1)?, servi par PHP"
		r"(?P<directory>, à l'adresse de son répertoire)?$"
	)
)
def served_implant(
	context: Context,
	site: Site,
	php_servers: list[subprocess.Popen[bytes]],
	name: str,
	directory: str | None,
	old: str | None,
) -> None:
	site.implanted = implant.new_implant()
	text = implant.script(site.implanted)
	if old is not None:
		text = _first_version(text)
	(site.directory / site.implanted.name).write_text(text, encoding="utf-8")
	address = _serve(php_servers, site.directory)
	secrets = {PRIVATE_KEY: site.implanted.private_key, IMPLANT_TOKEN: site.implanted.token}
	context.destination = Destination(
		name=name,
		transport=ImplantTransport.name,
		url=_implant_url(address, site.implanted.name, directory=directory is not None),
		attempts=1,
		delay=0.0,
		settings=Generated(site.implanted.name, site.implanted.public_key, implant.VERSION).public(),
		secrets=secrets,
	)
	save_parameter(context, model.DESTINATIONS, name, model.destination_public(context.destination), secrets)


def _first_version(text: str) -> str:
	"""Le script tel que l'écrivait le plugin avant https://github.com/dascritch/machincast/issues/781 : sans version, ni
	l'en-tête qui la donne."""
	kept = []
	for line in text.splitlines(keepends=True):
		if "MACHINCAST_IMPLANT_VERSION" not in line:
			kept.append(line)
	return "".join(kept)


@given(
	parsers.parse(
		"la destination « {name} » envoyée par un implant PHP, généré avant que l'implant ne donne sa version"
	)
)
def legacy_implant(context: Context, name: str) -> None:
	"""Enregistrée sans la version de son implant (https://github.com/dascritch/machincast/issues/781)."""
	generated = implant.new_implant()
	secrets = {PRIVATE_KEY: generated.private_key, IMPLANT_TOKEN: generated.token}
	destination = Destination(
		name=name,
		transport=ImplantTransport.name,
		url=f"https://exemple.test/{generated.name}",
		settings={"implant": generated.name, "public_key": generated.public_key},
		secrets=secrets,
	)
	save_parameter(context, model.DESTINATIONS, name, model.destination_public(destination), secrets)


@then(parsers.parse("la fenêtre dit « {text} »"))
def window_says(context: Context, text: str) -> None:
	assert text in panel(context).note.text()


@then(parsers.parse("le bouton « {text} » est proposé"))
def button_offered(context: Context, text: str) -> None:
	button = panel(context).button
	assert (button.text(), button.isEnabled()) == (text, True)


@then(parsers.parse("la destination « {name} » est enregistrée, avec un implant de la version {version:d}"))
def implant_version_saved(context: Context, name: str, version: int) -> None:
	assert stored_parameter(context, model.DESTINATIONS, name).public["implant_version"] == version


@then(parsers.parse("le script embarque sa version, {version:d}"))
def script_version(site: Site, version: int) -> None:
	assert f"const MACHINCAST_IMPLANT_VERSION = {version};" in _script(site).read_text(encoding="utf-8")


@then("le modèle du script de l'implant a l'empreinte SHA-256 de sa version :")
def script_digest(datatable: list[list[str]]) -> None:
	"""Un script changé sans changer de version ne serait pas signalé à remplacer : sa version, ce qui la justifie et
	l'empreinte de son modèle vont ensemble (https://github.com/dascritch/machincast/issues/781)."""
	digests = {}
	for version, digest in datatable[1:]:
		digests[int(version)] = digest
	assert max(digests) == implant.VERSION
	assert implant.VERSION in implant.CHANGES
	assert hashlib.sha256(implant.PHP.encode("utf-8")).hexdigest() == digests[implant.VERSION], (
		"le modèle du script a changé : augmenter implant.VERSION, le justifier dans implant.CHANGES, noter l'empreinte"
	)


@then(parsers.parse("l'implant répond {code:d}, et donne sa version, {version:d}"))
def implant_gives_version(context: Context, code: int, version: int) -> None:
	assert context.outcome is not None
	assert (context.outcome.status, _version(context.outcome)) == (code, str(version)), context.outcome


@then(parsers.parse("l'implant répond {code:d}, sans donner sa version"))
def implant_hides_version(context: Context, code: int) -> None:
	assert context.outcome is not None
	assert (context.outcome.status, _version(context.outcome)) == (code, None), context.outcome


@then(parsers.parse("le répertoire de l'implant contient bientôt « {filename} » : « {content} »"))
def deposited(site: Site, filename: str, content: str) -> None:
	path = site.directory / filename

	def written() -> bool:
		return (path.is_file()) and (path.read_text(encoding="utf-8") == content)

	eventually(written, f"{filename} dans {list(site.directory.iterdir())}")


def _crafted(context: Context, site: Site, deviation: str) -> Outcome:
	"""Un envoi à l'implant, écarté de ce qu'enverrait sa destination comme le dit le scénario."""
	assert (context.destination is not None) and (site.implanted is not None)
	token = site.implanted.token
	private_key = site.implanted.private_key
	instant = int(time.time())
	files = {"onair.xml": b"<onair/>"}
	query = f"?{token}"
	found = re.match(r"au fichier « (.+) »$", deviation)
	if found is not None:
		files = {found.group(1): b"<onair/>"}
	match deviation:
		case "sans jeton":
			query = ""
		case "avec un autre jeton":
			query = "?AAAAAAAA"
		case "avec un second argument":
			query = f"?{token}&a=1"
		case "signé d'une autre clé":
			private_key = implant.new_implant().private_key
		case "signé il y a 10 minutes":
			instant -= 600
		case "sans fichier":
			files = {}
	body = implant.payload(files)
	headers = implant.signed_headers(private_key, instant, body)
	method = "POST"
	if deviation == "en GET":
		method = "GET"
		body = b""
	return post(f"{context.destination.url}{query}", body, headers, method)


@when(parsers.parse("l'implant reçoit un envoi {deviation}"))
def implant_receives(context: Context, site: Site, deviation: str) -> None:
	context.outcome = _crafted(context, site, deviation)


@then(parsers.parse("l'implant répond {code:d}"))
def implant_code(context: Context, code: int) -> None:
	assert context.outcome is not None
	assert context.outcome.status == code, context.outcome


@then("le répertoire de l'implant ne contient que son script")
def only_script(site: Site) -> None:
	assert site.implanted is not None
	names = []
	for path in site.directory.iterdir():
		names.append(path.name)
	assert names == [site.implanted.name]


@then("le bouton « Générer l'implant PHP… » est inactif")
def generate_disabled(context: Context) -> None:
	assert not panel(context).button.isEnabled()


@then(parsers.parse("le répertoire de l'implant contient bientôt le document d'essai « {filename} »"))
def implant_trial(site: Site, filename: str) -> None:
	directory = site.directory
	eventually(lambda: is_trial(directory / filename), f"{directory / filename}")


def _implant_url(address: str, name: str, *, directory: bool) -> str:
	"""L'adresse du script, ou celle de son répertoire seul, l'erreur courante."""
	if directory:
		return f"{address}/"
	return f"{address}/{name}"


@then("le nom du script se sélectionne dans la fenêtre")
def selectable_name(context: Context, site: Site) -> None:
	note = panel(context).note
	assert _script(site).name in note.text()
	assert note.textInteractionFlags() & Qt.TextInteractionFlag.TextSelectableByMouse


@then("le presse-papiers contient le nom du script")
def clipboard(site: Site) -> None:
	assert QGuiApplication.clipboard().text() == _script(site).name


@then("le résultat dit le nom du script")
def result_names_script(context: Context, site: Site) -> None:
	assert site.implanted is not None
	assert site.implanted.name in window(context).result.text()
