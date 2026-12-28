"""Scénarios d'install.sh pour nginx, devant l'intranet (https://github.com/dascritch/machincast/issues/1183)."""

import subprocess
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from machincast import created_files, installation, service
from machincast.configuration import PROJECT_DIRECTORY, load
from machincast.webserver import certificate, process
from tests.database_fixtures import sample_configuration_path

scenarios("installation_nginx.feature")

INSTALL = (PROJECT_DIRECTORY / "install.sh").read_text(encoding="utf-8")
SHARED = ("choisir_couleurs", "etape", "info", "annonce", "avertissement", "echec", "executer")
"""Les fonctions d'install.sh dont toutes les autres se servent."""


def _function(name: str) -> str:
	start = INSTALL.index(f"\n{name}() {{")
	return INSTALL[start : INSTALL.index("\n}\n", start)] + "\n}"


def _packages(name: str) -> str:
	"""La ligne d'install.sh qui donne cette liste de paquets."""
	(line,) = [line for line in INSTALL.splitlines() if line.startswith(f"{name}=(")]
	return line


@dataclass
class Context:
	directory: Path
	variables: dict[str, str] = field(default_factory=dict)
	shown: list[str] = field(default_factory=list)

	def simulate(self, function: str, *others: str, script: Sequence[str] = ()) -> None:
		"""La fonction d'install.sh, en simulation : ce qu'elle aurait lancé ; script, ce que le scénario imite."""
		lines = [
			"set -euo pipefail",
			f'. "{PROJECT_DIRECTORY / "bin" / "i18n.bash"}"',
			f'charger_messages "{PROJECT_DIRECTORY}"',
			"SIMULATION=true",
			"VERBEUX=true",
			"RESEAU=true",
			"DEV=false",
			"PAQUETS=(postgresql)",
			_packages("PAQUETS_DEV"),
			f'PAQUETS_DU_SERVICE=(nginx)\nCOMPTE_INTRANET="{service.INTRANET_ACCOUNT}"\nCOMPTE_NGINX="{service.NGINX_ACCOUNT}"',
			"getent() { false; }",
		]
		for name, value in self.variables.items():
			lines.append(f'{name}="{value}"')
		for name in (*SHARED, *others, function):
			lines.append(_function(name))
		lines.extend([*script, "choisir_couleurs", function])
		result = subprocess.run(
			["bash", "-c", "\n".join(lines)], capture_output=True, text=True, timeout=10, check=False
		)
		assert result.returncode == 0, result.stderr
		self.shown = []
		for line in result.stdout.splitlines():
			if "[simulation] " in line:
				self.shown.append(line.partition("[simulation] ")[2])


@pytest.fixture
def context(tmp_path: Path) -> Context:
	return Context(tmp_path)


# ─── Le compte et l'unité ──────────────────────────────────


@when("install.sh crée les comptes de l'intranet, en simulation")
def create_accounts(context: Context) -> None:
	context.simulate("creer_les_comptes_de_l_intranet", "creer_un_compte_isole")


@then(
	parsers.parse(
		"il crée les comptes « {first} » et « {second} », sans mot de passe, ni shell, ni autre groupe",
	)
)
def created_accounts(context: Context, first: str, second: str) -> None:
	expected = "sudo useradd --system --user-group --home-dir /nonexistent --no-create-home --shell /usr/sbin/nologin"
	assert len(context.shown) == 2, context.shown
	for line, account in zip(context.shown, (first, second), strict=True):
		assert (line.startswith(expected), line.endswith(f" {account}"), "--groups" in line) == (True, True, False)


@then("install.sh installe l'unité de nginx, et la retire avec son compte et le service")
def installed_unit() -> None:
	text = (PROJECT_DIRECTORY / "install.sh").read_text(encoding="utf-8")
	assert f'UNITE_NGINX="{service.NGINX_UNIT}"' in text
	assert f'COMPTE_NGINX="{service.NGINX_ACCOUNT}"' in text
	pair = '"nginx-unit:${FICHIER_UNITE_NGINX}"'
	assert pair in _function("installer_service")
	assert pair in _function("fichiers_du_service_perimes")
	assert '"${FICHIER_UNITE_NGINX}"' in _function("adopter_les_fichiers")
	removing = _function("retirer_service")
	assert '"${FICHIER_UNITE_NGINX}"' in removing
	assert 'executer sudo userdel "${COMPTE_NGINX}"' in removing
	assert installation.INTRANET_DISABLED == process.DISABLED_CODE


# ─── Le certificat ─────────────────────────────────────────


@given("un certificat et sa clé dans le répertoire d'état du serveur intranet")
def former_certificate(context: Context) -> None:
	former = context.directory / "webserver"
	former.mkdir()
	for name in (certificate.CERTIFICATE, certificate.KEY):
		(former / name).write_text("essai", encoding="utf-8")
	context.variables = {
		"ETAT_INTRANET": str(former),
		"ETAT_NGINX": str(context.directory / "nginx"),
		"LISTE_FICHIERS": str(context.directory / "fichiers-machincast.txt"),
		"RACINE": str(PROJECT_DIRECTORY),
	}


def _entrust(context: Context) -> None:
	context.simulate("confier_le_certificat_a_nginx", "existe_pour_root", "fichiers_crees", "desinscrire")


@when("install.sh confie le certificat à nginx, en simulation")
def entrust(context: Context) -> None:
	_entrust(context)


@then("il les déplace dans le répertoire d'état de nginx, à son compte")
def moved(context: Context) -> None:
	former, new = context.directory / "webserver", context.directory / "nginx"
	account = service.NGINX_ACCOUNT
	assert context.shown[0] == f"sudo install -d --owner={account} --group={account} --mode=700 {new}"
	for name in (certificate.CERTIFICATE, certificate.KEY):
		copied = f"sudo install --owner={account} --group={account} --mode=600 {former / name} {new / name}"
		removed = f"sudo rm --force {former / name}"
		assert context.shown.index(removed) == context.shown.index(copied) + 1, context.shown


@then("il ne remplace pas un certificat que nginx a déjà")
def kept(context: Context) -> None:
	new = context.directory / "nginx"
	new.mkdir()
	(new / certificate.KEY).write_text("celle de nginx", encoding="utf-8")
	_entrust(context)
	assert context.shown == []


# ─── Le paquet ─────────────────────────────────────────────


@given(parsers.re(r"un poste (?P<state>sans nginx|où nginx est déjà là)"))
def computer(context: Context, state: str) -> None:
	program = context.directory / "nginx"
	if state == "où nginx est déjà là":
		program.write_text("", encoding="utf-8")
	context.variables = {"PROGRAMME_NGINX": str(program)}


@when(parsers.re(r"install.sh installe les paquets, (?P<mode>.+), en simulation"))
def install_packages(context: Context, mode: str) -> None:
	context.variables["SERVICE"] = str(mode == "avec le service").lower()
	context.variables["DEV"] = str(mode == "avec --dev").lower()
	context.simulate("installer_paquets")


@then(parsers.re(r"il (?P<verdict>installe|n'installe pas) nginx"))
def installs(context: Context, verdict: str) -> None:
	(line,) = [line for line in context.shown if "apt-get install" in line]
	assert line.endswith(" nginx") is (verdict == "installe"), line


@then(parsers.re(r"il (?P<verdict>empêche|n'empêche pas) le nginx par défaut de démarrer"))
def never_starts_default(context: Context, verdict: str) -> None:
	"""Masqué avant l'installation du paquet, puis laissé désactivé, à l'administrateur."""
	about_nginx = [line for line in context.shown if ("nginx.service" in line) or ("apt-get install" in line)]
	installing = next(line for line in context.shown if "apt-get install" in line)
	expected = [installing]
	if verdict == "empêche":
		expected = [
			"sudo systemctl mask nginx.service",
			installing,
			"sudo systemctl unmask nginx.service",
			"sudo systemctl disable nginx.service",
		]
	assert about_nginx == expected


# ─── Le nginx du poste, au choix ───────────────────────────


@when(
	parsers.parse("je lance « python -m machincast.installation {action} »"),
	target_fixture="written",
)
def written(action: str, capsys: pytest.CaptureFixture[str]) -> list[str]:
	assert installation.ACTIONS[action](load(sample_configuration_path())) == 0
	return [line for line in capsys.readouterr().out.splitlines() if not line.startswith("#")]


@then(parsers.parse("il n'inclut que « {path} »"))
def only_includes(written: list[str], path: str) -> None:
	assert written == [f"include {path};"]


@then(parsers.parse("install.sh l'installe en « {path} » si nginx est là, et le retire avec le service"))
def include_in_install(path: str) -> None:
	text = (PROJECT_DIRECTORY / "install.sh").read_text(encoding="utf-8")
	assert f'FICHIER_INCLUSION_NGINX="{path}"' in text
	step = '[[ ! -e "${PROGRAMME_NGINX}" ]] || installer_fichier nginx-include "${FICHIER_INCLUSION_NGINX}" || true'
	assert step in _function("installer_service")
	assert '"${FICHIER_INCLUSION_NGINX}"' in _function("adopter_les_fichiers")
	assert '"${FICHIER_INCLUSION_NGINX}"' in _function("retirer_service")


@given(
	parsers.re(
		r"un poste (?P<state>sans nginx|où nginx tourne), et (?P<installed>un premier service|un service déjà installé)"
	)
)
def computer_and_service(context: Context, state: str, installed: str) -> None:
	context.variables = {
		"SERVICE_DEJA_INSTALLE": str(installed == "un service déjà installé").lower(),
		"NGINX_TOURNE": str(state == "où nginx tourne").lower(),
	}


@when(
	parsers.re(
		r"install.sh choisit le nginx de l'intranet, (?:sans option|avec (?P<option>\S+)),"
		r" la réponse étant « (?P<response>oui|non) »"
	)
)
def choose_nginx(context: Context, option: str | None, response: str) -> None:
	chosen = {None: "demander", "--system-nginx": "poste", "--own-nginx": "machincast"}
	context.variables["NGINX_CHOISI"] = chosen[option]
	context.variables["SIMULATION"] = "false"
	answer = {"oui": "true", "non": "false"}[response]
	context.simulate(
		"choisir_le_nginx",
		script=[
			'systemctl() { [[ "$*" == "is-active --quiet nginx.service" ]] && "${NGINX_TOURNE}"; }',
			'sudo() { echo "[simulation] sudo $*"; }',
			"peut_demander() { true; }",
			f'interroger() {{ echo "[simulation] question"; {answer}; }}',
			'installation() { echo "[simulation] $1"; }',
		],
	)


@then(
	parsers.re(
		r"il (?P<verdict>pose|ne pose pas) la question, et choisit (?P<choice>le nginx du poste|son propre nginx|rien)"
	)
)
def nginx_chosen(context: Context, verdict: str, choice: str) -> None:
	expected = {"le nginx du poste": ["system-nginx"], "son propre nginx": ["own-nginx"], "rien": []}[choice]
	if verdict == "pose":
		expected = ["question", *expected]
	assert context.shown == expected


@given(parsers.parse("un fichier de configuration dont l'intranet a : {values}"))
def configuration_file(context: Context, values: str) -> None:
	path = context.directory / "machincast.toml"
	sample = sample_configuration_path().read_text(encoding="utf-8")
	path.write_text(f"{sample}\n[intranet]\n# à garder\n" + "\n".join(values.split(", ")) + "\n", encoding="utf-8")
	created_files.use(path)
	created_files.record([path])


@when(parsers.parse("je lance l'action « {action} » de l'installation"))
def launch_action(context: Context, action: str) -> None:
	assert installation.ACTIONS[action](load(context.directory / "machincast.toml")) == 0


@then(parsers.re(r"l'intranet de ce fichier passe par (?P<chosen>son propre nginx|le nginx du poste)"))
def file_nginx(context: Context, chosen: str) -> None:
	settings = load(context.directory / "machincast.toml").intranet
	assert (settings.system_nginx, settings.port) == (chosen == "le nginx du poste", 9443)


@then("ses commentaires et ses autres réglages sont gardés")
def rest_kept(context: Context) -> None:
	text = (context.directory / "machincast.toml").read_text(encoding="utf-8")
	assert text.startswith(sample_configuration_path().read_text(encoding="utf-8"))
	assert "# à garder\nport = 9443\n" in text
