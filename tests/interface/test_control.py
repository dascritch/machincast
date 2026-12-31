"""Scénarios du pilotage de la diffusion depuis l'interface (https://github.com/dascritch/machincast/issues/25).

Les étapes de la fenêtre et de ses menus sont dans tests/interface_steps.py. systemctl et le terminal du poste sont
remplacés par des imitations, en tête du PATH : un script qui note ses arguments, et répond selon les variables
d'environnement que règle le scénario.
"""

import json
import os
import re
import subprocess
import sys
import time
import tomllib
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import pytest
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QLabel, QPushButton
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast import created_files, maintenance, plugins
from machincast.clock import FixedClock
from machincast.configuration import PROJECT_DIRECTORY, Intranet, load
from machincast.installation import systemd_unit
from machincast.interface import broadcast_status, control, dialogs, intranet_switch, plugins_page
from machincast.interface.control import service_configuration
from machincast.interface.plugins_page import Offered, PluginWindow
from machincast.service import INTRANET_UNIT
from machincast.webserver import process
from tests.interface_steps import Context, configuration_file, window
from tests.waiting import quiet, settle

scenarios("control.feature")

SYSTEMCTL = """#!/bin/sh
if [ "$1" != show ]; then
	# Sa session et son terminal, de /proc, sans autre commande que le shell : « session tty_nr pid ».
	( read -r stat < /proc/$$/stat; set -- ${stat}; echo "$6 $7 $$" ) >> "${MACHINCAST_TEST_SYSTEMCTL}.session"
fi
echo "$*" >> "${MACHINCAST_TEST_SYSTEMCTL}"
if [ "$1" = show ]; then
	# nginx, qui suit l'unité du serveur intranet, peut s'être arrêté seul.
	if [ "$2" = machincast-nginx.service ] && [ -n "${MACHINCAST_TEST_ARRET_NGINX}" ]; then
		printf 'ActiveState=activating\nSubState=auto-restart\nExecMainStatus=%s\n' "${MACHINCAST_TEST_ARRET_NGINX}"
		exit 0
	fi
	case "$*" in *LoadState*) echo "LoadState=$(cat "${MACHINCAST_TEST_SERVICE}/charge")" ;; esac
	case "$*" in *ActiveState*) echo "ActiveState=$(cat "${MACHINCAST_TEST_SERVICE}/actif")" ;; esac
	case "$*" in *SubState*) echo "SubState=$(cat "${MACHINCAST_TEST_SERVICE}/sous" 2>/dev/null)" ;; esac
	case "$*" in *ExecMainStatus*) echo "ExecMainStatus=$(cat "${MACHINCAST_TEST_SERVICE}/code" 2>/dev/null)" ;; esac
	case "$*" in *InvocationID*) echo "InvocationID=$(cat "${MACHINCAST_TEST_SERVICE}/lancement" 2>/dev/null)" ;; esac
	exit 0
fi
if [ -n "${MACHINCAST_TEST_ERREUR}" ]; then
	echo "${MACHINCAST_TEST_ERREUR}" >&2
	exit 4
fi
case "$1" in
	start | restart)
		echo active > "${MACHINCAST_TEST_SERVICE}/actif"
		echo running > "${MACHINCAST_TEST_SERVICE}/sous"
		echo "$$" > "${MACHINCAST_TEST_SERVICE}/lancement"
		if [ -n "${MACHINCAST_TEST_ARRET}" ]; then
			# Machin player lancé, puis aussitôt sorti : « code actif sous ».
			set -- ${MACHINCAST_TEST_ARRET}
			echo "$1" > "${MACHINCAST_TEST_SERVICE}/code"
			echo "$2" > "${MACHINCAST_TEST_SERVICE}/actif"
			echo "$3" > "${MACHINCAST_TEST_SERVICE}/sous"
		fi
		;;
	stop) echo inactive > "${MACHINCAST_TEST_SERVICE}/actif" ;;
esac
"""
"""systemctl imité : « show » donne les propriétés demandées de l'état du service, noté dans deux fichiers ; les
autres verbes le changent, chaque démarrage avec un nouvel InvocationID, ou échouent avec l'erreur et le code de
systemctl pour une autorisation refusée (4) ; ils notent leur session et leur terminal
(https://github.com/dascritch/machincast/issues/558), avant leur appel, que les étapes attendent
(https://github.com/dascritch/machincast/issues/1045)."""
JOURNALCTL = """#!/bin/sh
echo "$*" >> "${MACHINCAST_TEST_JOURNALCTL}.log"
cat "${MACHINCAST_TEST_JOURNALCTL}" 2>/dev/null
"""
"""journalctl imité : il note ses arguments, et répond les lignes du journal que donne le scénario."""
TERMINAL = """#!/bin/sh
if [ -e "${MACHINCAST_TEST_ESSAI}" ]; then echo arrêtée; else echo aucune; fi > "${MACHINCAST_TEST_TERMINAL}.essai"
for argument in "$@"; do
	echo "${argument}"
done > "${MACHINCAST_TEST_TERMINAL}.en-cours"
mv "${MACHINCAST_TEST_TERMINAL}.en-cours" "${MACHINCAST_TEST_TERMINAL}"
"""
"""Un terminal imité : il note ses arguments, un par ligne, et si une diffusion d'essai s'était arrêtée avant. Son
fichier, dont les étapes attendent l'existence, n'apparaît qu'entier
(https://github.com/dascritch/machincast/issues/1045)."""
TRIAL_PLAYER = """
import signal, sys, time
from pathlib import Path
from machincast.player.publication import state_message
from machincast.player.state import StateSocket

socket = StateSocket(Path(sys.argv[1]))
socket.open_()
socket.publish(state_message({"timestamp": "2026-10-20T16:40:00+02:00", "state": sys.argv[3]}))


def stop(_signal_number, _frame):
	# Comme Machin player : un dernier état pendant que le passage en cours se termine, puis la socket se ferme.
	socket.publish(state_message({"timestamp": "2026-10-20T16:40:01+02:00", "state": "dead_air"}))
	time.sleep(0.5)
	Path(sys.argv[2]).write_text("SIGTERM", encoding="utf-8")
	socket.shut_down()
	sys.exit(0)


signal.signal(signal.SIGTERM, stop)
while True:
	time.sleep(1)
"""
"""Un Machin player lancé à la main : il annonce la diffusion sur sa socket d'état, s'arrête proprement à SIGTERM."""
HAND_INTRANET = """
import signal, sys, time
from pathlib import Path
from machincast.webserver import process


def stop(_signal_number, _frame):
	Path(sys.argv[2]).write_text("SIGTERM", encoding="utf-8")
	sys.exit(0)


signal.signal(signal.SIGTERM, stop)
with process.recorded(Path(sys.argv[1])):
	while True:
		time.sleep(1)
"""
"""Un Machin webserver lancé sans le service : son PID noté, il s'arrête à SIGTERM ; lancé par un script nommé
Machin_webserver, comme le vrai."""
STATES = {"arrêté": "inactive", "en marche": "active", "en échec": "failed"}


@dataclass
class Demo:
	"""Le Machin demo d'un scénario, et le fichier où il note qu'il est prévenu."""

	process: subprocess.Popen[bytes]
	told: Path


class Station:
	def __init__(self, directory: Path) -> None:
		self.commands = directory / "commandes"
		self.commands.mkdir()
		self.systemctl = directory / "systemctl.log"
		self.terminal = directory / "terminal.log"
		self.service = directory / "service"
		self.service.mkdir()
		self.trial: subprocess.Popen[bytes] | None = None
		self.intranet: subprocess.Popen[bytes] | None = None
		self.intranet_state = directory / "intranet"
		self.intranet_stop = directory / "intranet.signal"
		self.trial_stop = directory / "essai.signal"

	def imitate(self, name: str, script: str) -> None:
		path = self.commands / name
		path.write_text(script, encoding="utf-8")
		path.chmod(0o755)

	def set_(self, load: str, active: str) -> None:
		(self.service / "charge").write_text(f"{load}\n", encoding="utf-8")
		(self.service / "actif").write_text(f"{active}\n", encoding="utf-8")

	def calls(self) -> list[str]:
		if not self.systemctl.exists():
			return []
		return self.systemctl.read_text(encoding="utf-8").splitlines()


@pytest.fixture
def station(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Station]:
	fake = Station(tmp_path)
	fake.imitate("systemctl", SYSTEMCTL)
	fake.imitate("journalctl", JOURNALCTL)
	monkeypatch.setenv("MACHINCAST_TEST_JOURNALCTL", str(tmp_path / "journal"))
	monkeypatch.setenv("MACHINCAST_TEST_ARRET", "")
	monkeypatch.setenv("MACHINCAST_TEST_ARRET_NGINX", "")
	# Le suivi du démarrage, en dixièmes de seconde (https://github.com/dascritch/machincast/issues/376).
	monkeypatch.setattr(control, "STARTUP_WINDOW", 0.5)
	monkeypatch.setattr(control, "STARTUP_STEP", 0.1)
	monkeypatch.setattr(control, "AUTHENTICATION_WINDOW", 1.0)
	monkeypatch.setenv("PATH", f"{fake.commands}{os.pathsep}{os.environ['PATH']}")
	monkeypatch.setenv("MACHINCAST_TEST_SYSTEMCTL", str(fake.systemctl))
	monkeypatch.setenv("MACHINCAST_TEST_TERMINAL", str(fake.terminal))
	monkeypatch.setenv("MACHINCAST_TEST_SERVICE", str(fake.service))
	monkeypatch.setenv("MACHINCAST_TEST_ESSAI", str(fake.trial_stop))
	monkeypatch.setenv("MACHINCAST_TEST_ERREUR", "")
	# Le PID d'un Machin webserver lancé sans le service : jamais celui du compte qui lance les tests.
	monkeypatch.setenv("STATE_DIRECTORY", str(fake.intranet_state))
	yield fake
	for launched in (fake.trial, fake.intranet):
		if launched is not None:
			launched.kill()
			launched.wait()


@pytest.fixture(autouse=True)
def intranet_alerts(monkeypatch: pytest.MonkeyPatch) -> list[str]:
	"""Les alertes du serveur intranet, notées au lieu d'être montrées (https://github.com/dascritch/machincast/issues/558)."""
	shown: list[str] = []
	monkeypatch.setattr(dialogs, "warn_intranet", lambda _parent, text: shown.append(text))
	return shown


@given(parsers.re(r"le service de diffusion installé, (?P<state>arrêté|en marche|en échec)"))
def installed_service(station: Station, state: str) -> None:
	station.set_("loaded", STATES[state])


@given("le service de diffusion non installé")
def service_absent(station: Station) -> None:
	station.set_("not-found", "inactive")


@given(parsers.parse("systemctl refuse en disant « {error} »"))
def refusal(monkeypatch: pytest.MonkeyPatch, error: str) -> None:
	monkeypatch.setenv("MACHINCAST_TEST_ERREUR", error)


@given(
	parsers.re(
		r"Machin player qui s'arrête aussitôt lancé par le service, avec le code (?P<code>\d+), le service "
		r"(?P<state>en échec|relancé par systemd)"
	)
)
def immediate_stop(monkeypatch: pytest.MonkeyPatch, code: str, state: str) -> None:
	active, sub = {"en échec": ("failed", "failed"), "relancé par systemd": ("activating", "auto-restart")}[state]
	monkeypatch.setenv("MACHINCAST_TEST_ARRET", f"{code} {active} {sub}")


@given(parsers.parse("le journal du service qui finit par « {line} »"))
def service_journal(tmp_path: Path, line: str) -> None:
	(tmp_path / "journal").write_text(f"Started machincast.service\n{line}\n", encoding="utf-8")


@then(parsers.parse("une alerte dit bientôt « {text} »"))
def alert_soon(interface: Context, qtbot: QtBot, text: str) -> None:
	def said_alone() -> bool:
		said_list = []
		for said, _journal in interface.not_started:
			said_list.append(said)
		return said_list == [text]

	qtbot.waitUntil(said_alone, timeout=5000)


@then(parsers.parse("elle montre en détails les lignes du journal « {first} » et « {second} »"))
def alert_journal(interface: Context, first: str, second: str) -> None:
	said_list = []
	for _said, journal in interface.not_started:
		said_list.append(journal)
	assert said_list == [[first, second]]


@then("aucune alerte ne dit que la diffusion n'a pas démarré")
def no_alert(interface: Context) -> None:
	assert interface.not_started == []


@given(parsers.parse("le terminal « {name} » du poste"))
def terminal(station: Station, name: str) -> None:
	station.imitate(name, TERMINAL)


@given("aucun terminal sur le poste")
def without_terminal(station: Station, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Seules les commandes imitées restent dans le PATH : aucun terminal n'y est."""
	monkeypatch.setenv("PATH", str(station.commands))


@given("la maintenance de la base non confirmée")
def refused_maintenance(interface: Context) -> None:
	interface.maintenance = False


@given(parsers.re(r"une diffusion d'essai qui (?P<doing>tourne|laisse un blanc), lancée à la main"))
def trial_broadcast(interface: Context, station: Station, doing: str) -> None:
	"""Dans un processus à part, sur la socket d'état où l'interface la cherche : c'est lui qu'arrête SIGTERM."""
	socket = interface.directory / "lecture.sock"
	state = {"tourne": "playing", "laisse un blanc": "dead_air"}[doing]
	station.trial = subprocess.Popen([sys.executable, "-c", TRIAL_PLAYER, str(socket), str(station.trial_stop), state])


@when("le service de diffusion passe en marche")
def running(station: Station) -> None:
	station.set_("loaded", "active")


@when("le service de diffusion s'installe, arrêté")
def service_installation(station: Station) -> None:
	"""./install.sh --service, lancé pendant que l'interface est ouverte."""
	station.set_("loaded", "inactive")


@when("l'état du binaire lecture est bientôt « En diffusion » sur l'onglet Antenne")
def broadcast_on_on_air(interface: Context, qtbot: QtBot) -> None:
	caption = window(interface).home.ui.playback_state
	qtbot.waitUntil(lambda: caption.text() == "En diffusion", timeout=5000)


@then(parsers.parse("systemctl a reçu bientôt « {call} »"))
def received_call(station: Station, qtbot: QtBot, call: str) -> None:
	qtbot.waitUntil(lambda: call in station.calls(), timeout=5000)


@then("systemctl n'a reçu que des demandes d'état")
def state_requests(station: Station) -> None:
	calls = station.calls()
	assert calls, calls
	for call in calls:
		assert call.startswith("show "), calls


@then(parsers.parse("la barre d'état annonce bientôt « {text} »"))
def announces_soon(interface: Context, qtbot: QtBot, text: str) -> None:
	bar = window(interface).statusBar()
	qtbot.waitUntil(lambda: bar.currentMessage() == text, timeout=5000)


@then("la barre d'état ne signale pas d'installation à terminer")
def without_signal(interface: Context) -> None:
	assert not window(interface).without_service.isVisibleTo(window(interface))


@then(parsers.parse("la barre d'état signale « {text} », avec l'infobulle « {tooltip} »"))
def signal(interface: Context, text: str, tooltip: str) -> None:
	caption = window(interface).without_service
	assert caption.isVisibleTo(window(interface))
	assert (caption.text(), caption.toolTip()) == (text, tooltip)


@then(parsers.parse("le titre de l'onglet Antenne est « {title} »"))
def on_air_title(interface: Context, title: str) -> None:
	"""Le titre brut, témoin compris : les autres scénarios le lisent sans lui (tab_title)."""
	tabs = window(interface).ui.tabs
	assert tabs.tabText(tabs.indexOf(window(interface).home)) == title


def _status_style(interface: Context) -> str:
	return window(interface).home.ui.state_frame.styleSheet()


@then(
	parsers.parse("l'état de la diffusion est sur fond {background}, en texte {text}, avec un liseré {border} de 2 px")
)
def coloured_status(interface: Context, background: str, text: str, border: str) -> None:
	style = _status_style(interface)
	for part in (f"background-color: {background};", f"color: {text};", f"border: 2px solid {border};"):
		assert part in style, style


@then(
	parsers.parse(
		"l'état de la diffusion devient bientôt « {state} », sans fond coloré, avec un liseré {border} de 2 px"
	)
)
def uncoloured_status(interface: Context, qtbot: QtBot, state: str, border: str) -> None:
	caption = window(interface).home.ui.playback_state
	qtbot.waitUntil(lambda: caption.text() == state, timeout=5000)
	style = _status_style(interface)
	assert f"border: 2px solid {border};" in style, style
	assert "background-color" not in style, style


@then(parsers.parse("le titre de la fenêtre est « {title} »"))
def window_title(interface: Context, qtbot: QtBot, title: str) -> None:
	qtbot.waitUntil(lambda: window(interface).windowTitle() == title, timeout=5000)


@then(parsers.parse("sur le fond {background}, le texte de l'état de la diffusion est {text}"))
def contrasted(background: str, text: str) -> None:
	assert broadcast_status.contrasting_text(background) == text


@then(parsers.parse("la dernière ligne de la fenêtre ne dit pas « {text} »"))
def says_not(interface: Context, text: str) -> None:
	caption = window(interface).stopped_broadcast
	assert caption.text() == text
	assert not caption.isVisibleTo(window(interface))


@then(parsers.parse("la dernière ligne de la fenêtre dit bientôt « {text} »"))
def says_soon(interface: Context, qtbot: QtBot, text: str) -> None:
	"""Un élément permanent de la barre d'état : aucun message ne le recouvre."""
	caption = window(interface).stopped_broadcast
	assert caption.text() == text
	qtbot.waitUntil(lambda: caption.isVisibleTo(window(interface)), timeout=5000)
	assert caption.parent() is window(interface).statusBar()


@then("le terminal a lancé bientôt Machin player et Machin cast, comme le service")
def launches_in_terminal(station: Station, qtbot: QtBot) -> None:
	"""La commande de l'ExecStart de machincast.service, sans --config : la configuration du service."""
	qtbot.waitUntil(station.terminal.exists, timeout=5000)
	arguments = station.terminal.read_text(encoding="utf-8").splitlines()
	assert arguments == ["-e", str(PROJECT_DIRECTORY / "bin" / "Machin"), "trial"], arguments
	assert systemd_unit(PROJECT_DIRECTORY).count(f"ExecStart={PROJECT_DIRECTORY}/bin/Machin player\n") == 1


@given("l'interface lancée sur la configuration du service")
def on_service_configuration(interface: Context, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Le machincast.toml du répertoire de MachinCast n'est jamais touché : la copie des tests en tient lieu."""
	copies = configuration_file(interface)
	monkeypatch.setattr(control, "service_configuration", lambda: copies)


@then("la barre d'état annonce que la diffusion d'essai lit la configuration du service, et non celle de l'interface")
def announced_gap(interface: Context) -> None:
	expected = (
		f"{control.LAUNCHED} Elle lit {service_configuration()}, comme le service,"
		f" et non {configuration_file(interface)}, celle de l'interface."
	)
	assert window(interface).statusBar().currentMessage() == expected


@then("la diffusion d'essai s'est arrêtée par SIGTERM")
def stopped_trial(station: Station) -> None:
	assert station.trial is not None
	assert station.trial.wait(timeout=5) == 0
	assert station.trial_stop.read_text(encoding="utf-8") == "SIGTERM"


@then("le terminal a été lancé après l'arrêt de la diffusion d'essai")
def restarts_after_stop(station: Station) -> None:
	trial = station.terminal.with_name(f"{station.terminal.name}.essai")
	assert trial.read_text(encoding="utf-8") == "arrêtée\n"


@given(parsers.parse("l'emplacement « {directory} » choisi pour les sauvegardes de la maintenance"))
def chosen_location(interface: Context, directory: str) -> None:
	interface.chosen_backups = Path(directory)


@then(
	parsers.re(
		r"le terminal a lancé bientôt Machin maintenance-db, sur la configuration de l'interface, avec les sauvegardes"
		r" dans (?:« (?P<backups>[^»]+) »|le répertoire des sauvegardes de sa configuration), le terminal restant ouvert"
	)
)
def maintenance_in_terminal(interface: Context, station: Station, qtbot: QtBot, backups: str | None) -> None:
	"""Sans emplacement choisi, le répertoire des sauvegardes de la configuration de l'interface (backup.directory,
	https://github.com/dascritch/machincast/issues/347)."""
	directory = load(configuration_file(interface).resolve()).backup.directory
	if backups is not None:
		directory = Path(backups)
	qtbot.waitUntil(station.terminal.exists, timeout=5000)
	arguments = station.terminal.read_text(encoding="utf-8").splitlines()
	assert arguments == [
		"-e",
		str(PROJECT_DIRECTORY / "bin" / "Machin"),
		"--config",
		str(configuration_file(interface)),
		"maintenance-db",
		"--backups",
		str(directory),
		"--keep-open",
	], arguments


@then(
	"l'interface a demandé confirmation, avec l'emplacement des sauvegardes : le répertoire des sauvegardes de sa"
	" configuration"
)
def requested_confirmation(interface: Context) -> None:
	expected = load(configuration_file(interface).resolve()).backup.directory
	assert interface.questions == [f"maintenance : {expected}"], interface.questions


@then("le terminal n'a rien lancé")
def launched_nothing(station: Station) -> None:
	"""Le terminal se lance avant que la barre d'état ne le dise : après l'annonce, il n'y a plus rien à attendre."""
	assert not station.terminal.exists()


# ─── Paramètres du service (https://github.com/dascritch/machincast/issues/389) ───


@given("le fichier de configuration de l'interface noté tel qu'il est", target_fixture="noted_configuration")
def noted_configuration(interface: Context) -> str:
	return configuration_file(interface).read_text(encoding="utf-8")


@given(parsers.parse("les préférences régleront seulement la pré-écoute « {preview} »"))
def only_preview(interface: Context, preview: str) -> None:
	interface.audio_settings = (None, preview, None)  # type: ignore[assignment]


@then(parsers.re(r"la fenêtre ouverte est celle (?P<kind>des paramètres du service|des préférences de l'interface)"))
def opened_kind(interface: Context, kind: str) -> None:
	expected = "service"
	if kind == "des préférences de l'interface":
		expected = "interface"
	assert interface.shown_kinds == [expected]


def _audio(interface: Context) -> dict[str, object]:
	audio = tomllib.loads(configuration_file(interface).read_text(encoding="utf-8"))["audio"]
	assert isinstance(audio, dict)
	return audio


@then(parsers.parse("le fichier de configuration donne l'antenne « {device} »"))
def configured_on_air(interface: Context, device: str) -> None:
	assert _audio(interface).get("device") == device


@then(parsers.parse("le fichier de configuration donne la pré-écoute « {preview} »"))
def configured_preview(interface: Context, preview: str) -> None:
	assert _audio(interface).get("preview") == preview


@then("le fichier de configuration est revenu tel qu'il était")
def configuration_back(interface: Context, noted_configuration: str) -> None:
	assert configuration_file(interface).read_text(encoding="utf-8") == noted_configuration


@then("l'interface n'a pas d'antenne réglée")
def no_on_air(interface: Context) -> None:
	assert window(interface).audio.device is None


# ─── Export de la base (https://github.com/dascritch/machincast/issues/347) ───


@given(parsers.re(r"l'export de la base qui (?:réussit|échoue avec « (?P<error>[^»]+) »)"))
def database_export(station: Station, monkeypatch: pytest.MonkeyPatch, error: str | None) -> None:
	"""Un Machin imité, qui note ses arguments, un par ligne, et répond comme Machin backup-db : son journal sur la
	sortie d'erreur, chaque ligne horodatée. La base de production n'est jamais atteinte."""
	machin = station.commands.parent / "Machin"
	exported = station.commands.parent / "export.log"
	lines = ["#!/bin/bash", f': >"{exported}"', f'for argument; do echo "$argument" >>"{exported}"; done', "sleep 0.3"]
	if error is not None:
		lines += [f"echo '2026-11-17T13:00:00+01:00 {error}' >&2", "exit 1"]
	machin.write_text("\n".join(lines) + "\n", encoding="utf-8")
	machin.chmod(0o755)
	monkeypatch.setattr(control, "MACHIN", machin)


@then("la barre d'état annonce bientôt la base exportée dans le répertoire des sauvegardes de sa configuration")
def exported_announced(interface: Context, qtbot: QtBot) -> None:
	directory = load(configuration_file(interface).resolve()).backup.directory.absolute()
	text = f"Base exportée dans {directory}."
	bar = window(interface).statusBar()
	qtbot.waitUntil(lambda: bar.currentMessage() == text, timeout=5000)


@then(
	"l'export a lancé Machin backup-db sur la configuration de l'interface, dans le répertoire des sauvegardes de sa"
	" configuration"
)
def export_launched(interface: Context, station: Station) -> None:
	directory = load(configuration_file(interface).resolve()).backup.directory.absolute()
	arguments = (station.commands.parent / "export.log").read_text(encoding="utf-8").splitlines()
	assert arguments == ["--config", str(configuration_file(interface)), "backup-db", "--backups", str(directory)]


# ─── Export du fichier de paramètres (https://github.com/dascritch/machincast/issues/853) ───


@given(parsers.re(r"l'heure du poste à « (?P<instant>[^»]+) »"))
def station_time(monkeypatch: pytest.MonkeyPatch, instant: str) -> None:
	monkeypatch.setattr(maintenance, "CLOCK", FixedClock(datetime.fromisoformat(instant).astimezone()))


@given("la liste des fichiers de MachinCast qui suit la configuration de l'interface")
def listing_follows(interface: Context, monkeypatch: pytest.MonkeyPatch) -> None:
	created_files.use(configuration_file(interface))
	monkeypatch.setattr(created_files, "LIST", created_files.LIST)
	monkeypatch.setattr(created_files, "CONFIGURATION", created_files.CONFIGURATION)


@given("le répertoire des sauvegardes dans le répertoire du scénario")
def backups_in_scenario(interface: Context, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Sans cela, les sauvegardes iraient dans le dossier personnel du compte qui lance les tests."""
	directory = interface.directory / "sauvegardes"
	interface.backups = directory
	monkeypatch.setattr(control, "maintenance_backups", lambda _configuration: directory)


@given("un fichier à la place du répertoire des sauvegardes")
def file_instead_of_backups(interface: Context, monkeypatch: pytest.MonkeyPatch) -> None:
	blocker = interface.directory / "pas-un-repertoire"
	blocker.write_text("occupé\n", encoding="utf-8")
	monkeypatch.setattr(control, "maintenance_backups", lambda _configuration: blocker / "sauvegardes")


def exported_parameters(interface: Context, name: str) -> Path:
	return interface.backups / name


@then(
	parsers.re(
		r"le répertoire des sauvegardes du scénario contient « (?P<name>[^»]+) »,"
		r" identique au fichier de configuration"
	)
)
def parameters_exported(interface: Context, name: str) -> None:
	exported = exported_parameters(interface, name)
	assert exported.read_text(encoding="utf-8") == configuration_file(interface).read_text(encoding="utf-8")


@then(parsers.re(r"la barre d'état annonce le fichier de paramètres exporté sous « (?P<name>[^»]+) »"))
def parameters_announced(interface: Context, name: str) -> None:
	text = f"Fichier de paramètres exporté dans {exported_parameters(interface, name)}."
	assert window(interface).statusBar().currentMessage() == text


@then("ce fichier exporté est inscrit dans la liste des fichiers de MachinCast")
def parameters_listed(interface: Context) -> None:
	exported = exported_parameters(interface, "machincast-2026-12-14T13-30-05.toml")
	assert created_files.listed(exported)
	assert created_files.LIST is not None


@then("ce fichier exporté n'est lisible que par son propriétaire")
def parameters_private(interface: Context) -> None:
	exported = exported_parameters(interface, "machincast-2026-12-14T13-30-05.toml")
	assert exported.stat().st_mode & 0o777 == 0o600


@then("la barre d'état annonce un export du fichier de paramètres impossible")
def parameters_failed(interface: Context) -> None:
	text = window(interface).statusBar().currentMessage()
	assert text.startswith("Export du fichier de paramètres impossible : "), text


# ─── Serveur intranet (https://github.com/dascritch/machincast/issues/538) ───


@given(parsers.re(r"l'unité du serveur intranet (?P<state>installée|non installée)"))
def intranet_unit(station: Station, monkeypatch: pytest.MonkeyPatch, state: str) -> None:
	unit = station.commands.parent / INTRANET_UNIT
	if state == "installée":
		unit.write_text("[Unit]\n", encoding="utf-8")
	monkeypatch.setattr(intranet_switch, "UNIT_FILE", unit)


@given(parsers.re(r"les paramètres du service allumeront l'intranet sur « (?P<address>[^»]+) », port (?P<port>\d+)"))
def switch_on(interface: Context, address: str, port: str) -> None:
	interface.adjusted_intranet = Intranet(enabled=True, address=address, port=int(port))


@given(parsers.parse("les paramètres du service activeront le plugin « {name} »"))
def enable_plugin(interface: Context, name: str) -> None:
	assert name == "simulation"
	interface.simulation_plugin = False
	interface.adjusted_plugins = (name,)


DEMO = """
trap 'printf x >>"$1"' USR1
printf prêt >"$2"
while :; do sleep 0.05; done
"""
"""Un Machin demo imité : il note chaque fois que l'interface le prévient."""


@given("l'interface lancée par Machin demo", target_fixture="demo")
def launched_by_demo(interface: Context, qtbot: QtBot, tmp_path: Path) -> Iterator[Demo]:
	"""https://github.com/dascritch/machincast/issues/1171"""
	told, ready = tmp_path / "prévenu", tmp_path / "prêt"
	told.touch()
	with subprocess.Popen(["bash", "-c", DEMO, "demo", str(told), str(ready)]) as process:
		settle(qtbot, ready.exists)
		interface.demo = process.pid
		yield Demo(process, told)
		process.kill()


@given(parsers.parse("la variable d'environnement « {name} », à « {value} »"))
def environment(monkeypatch: pytest.MonkeyPatch, name: str, value: str) -> None:
	monkeypatch.setenv(name, value)


@when("l'interface cherche le Machin demo qui l'a lancée", target_fixture="launcher")
def finds_demo() -> int:
	return control.launched_by_demo()


@then(parsers.parse("elle trouve le processus {process:d}"))
def found_demo(launcher: int, process: int) -> None:
	assert launcher == process


@then(parsers.parse("la variable d'environnement « {name} » n'existe plus"))
def no_environment(name: str) -> None:
	assert name not in os.environ


@when("Machin demo est tué")
def demo_killed(demo: Demo) -> None:
	demo.process.kill()
	demo.process.wait()


@then(parsers.parse("Machin demo est prévenu {times:d} fois"))
def demo_told(qtbot: QtBot, demo: Demo, times: int) -> None:
	settle(qtbot, lambda: len(demo.told.read_text(encoding="utf-8")) >= times)
	quiet(qtbot, 200, reason="une fois de trop")
	assert len(demo.told.read_text(encoding="utf-8")) == times


@given("l'installation de ce plugin prend son temps", target_fixture="installation_end")
def slow_installation(interface: Context, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
	"""Son install.sh attend que le scénario le laisse finir."""
	assert interface.adjusted_plugins is not None
	(name,) = interface.adjusted_plugins
	end = tmp_path / "fin-installation"
	script = tmp_path / "install.sh"
	script.write_text(f"#!/bin/sh\nuntil [ -e '{end}' ]; do sleep 0.05; done\n", encoding="utf-8")
	script.chmod(0o755)
	installed = [Offered(name, name, "1.0", "", (), directory=tmp_path)]
	monkeypatch.setattr(plugins_page, "newly_enabled", lambda *_plugins: installed)
	return end


@when("l'installation du plugin se termine")
def installation_finished(installation_end: Path) -> None:
	installation_end.touch()


@then(parsers.parse("l'interface a chargé le plugin « {name} »"))
def plugin_loaded(name: str) -> None:
	assert name in plugins.active().names()


def _plugin_warning(interface: Context, monkeypatch: pytest.MonkeyPatch, name: str) -> str:
	"""Ce que la fenêtre du plugin dit de la diffusion en cours, vide si elle n'en dit rien."""
	shown: list[str] = []

	def opened(plugin_window: PluginWindow) -> None:
		for label in plugin_window.findChildren(QLabel, "outdated"):
			shown.append(label.text())

	monkeypatch.setattr(PluginWindow, "exec", opened)
	window(interface).open_plugin(Offered(name, name, "1.0", "", ()))
	return "".join(shown)


@then(parsers.parse("la fenêtre du plugin « {name} » n'avertit de rien"))
def no_plugin_warning(interface: Context, monkeypatch: pytest.MonkeyPatch, name: str) -> None:
	assert _plugin_warning(interface, monkeypatch, name) == ""


@then(parsers.parse("la fenêtre du plugin « {name} » avertit « {text} »"))
def plugin_warning(interface: Context, monkeypatch: pytest.MonkeyPatch, name: str, text: str) -> None:
	assert _plugin_warning(interface, monkeypatch, name) == text


@given("les paramètres du service éteindront l'intranet")
def switch_off(interface: Context) -> None:
	interface.adjusted_intranet = Intranet(enabled=False)


@given("le fichier de configuration de l'interface allume l'intranet")
def configured_on(interface: Context) -> None:
	_configure(interface, "[intranet]\nenabled = true\n")


def _configure(interface: Context, sections: str) -> None:
	"""Ajoute ces sections au fichier de configuration de l'interface."""
	path = configuration_file(interface)
	path.write_text(f"{path.read_text(encoding='utf-8')}\n{sections}", encoding="utf-8")


@given(
	parsers.re(
		r"le fichier de configuration de l'interface (?P<state>allume|éteint) l'intranet, et active les plugins"
		r" (?P<names>aucun|«.+)"
	)
)
def configured_with_plugins(interface: Context, state: str, names: str) -> None:
	"""https://github.com/dascritch/machincast/issues/999"""
	enabled = json.dumps(state == "allume")
	_configure(interface, f"[intranet]\nenabled = {enabled}\n[plugins]\nenabled = {json.dumps(_plugins(names))}\n")


@given(parsers.re(r"les paramètres du service activeront les plugins (?P<names>aucun|«.+)"))
def switch_plugins(interface: Context, names: str) -> None:
	interface.adjusted_plugins = tuple(_plugins(names))


def _plugins(names: str) -> list[str]:
	return re.findall(r"« ([^»]+) »", names)


@then(parsers.parse("le fichier de configuration allume l'intranet, sur le port {port:d}"))
def configured_intranet(interface: Context, port: int) -> None:
	intranet = load(configuration_file(interface)).intranet
	assert (intranet.enabled, intranet.port) == (True, port)


@then(parsers.parse("systemctl n'a pas reçu « {call} »"))
def not_received(station: Station, qtbot: QtBot, call: str) -> None:
	quiet(qtbot, 200, reason="systemctl, que lancerait l'interrupteur de l'intranet")
	assert call not in station.calls()


# ─── Serveur intranet sans le service (https://github.com/dascritch/machincast/issues/544) ───


@given(parsers.parse("Machin webserver qui s'arrête aussitôt lancé par son unité, avec le code {code:d}"))
def intranet_immediate_stop(monkeypatch: pytest.MonkeyPatch, code: int) -> None:
	monkeypatch.setenv("MACHINCAST_TEST_ARRET", f"{code} failed failed")


@given(parsers.parse("nginx qui s'arrête aussitôt lancé par son unité, avec le code {code:d}"))
def nginx_immediate_stop(monkeypatch: pytest.MonkeyPatch, code: int) -> None:
	"""https://github.com/dascritch/machincast/issues/1183"""
	monkeypatch.setenv("MACHINCAST_TEST_ARRET_NGINX", str(code))


@given(parsers.parse("le journal de l'unité de nginx qui finit par « {line} »"))
def nginx_journal(tmp_path: Path, line: str) -> None:
	(tmp_path / "journal").write_text(f"{line}\n", encoding="utf-8")


@given(parsers.parse("le journal de l'unité du serveur intranet qui finit par « {line} »"))
def intranet_journal(tmp_path: Path, line: str) -> None:
	(tmp_path / "journal").write_text(f"Started machincast-webserver.service\n{line}\n", encoding="utf-8")


@given("un Machin webserver lancé sans le service")
def hand_intranet(station: Station, qtbot: QtBot) -> None:
	# Un script nommé comme l'exécutable de Machin webserver : c'est ainsi qu'il se reconnaît
	# (https://github.com/dascritch/machincast/issues/550).
	script = station.commands.parent / process.EXECUTABLE
	script.write_text(HAND_INTRANET, encoding="utf-8")
	station.intranet = subprocess.Popen(
		[sys.executable, str(script), str(station.intranet_state), str(station.intranet_stop)]
	)
	qtbot.waitUntil(lambda: process.running_pid() == station.intranet.pid, timeout=5000)  # type: ignore[union-attr]


@given("un PID resté d'un Machin webserver arrêté brutalement")
def stale_pid(station: Station) -> None:
	ended = subprocess.Popen([sys.executable, "-c", "pass"])
	ended.wait()
	station.intranet_state.mkdir(parents=True, exist_ok=True)
	(station.intranet_state / process.PID_FILE).write_text(f"{ended.pid}\n", encoding="utf-8")
	assert process.running_pid() is None


@then("le Machin webserver lancé sans le service a reçu SIGTERM, et ne tourne plus")
def hand_intranet_stopped(station: Station, qtbot: QtBot) -> None:
	launched = station.intranet
	assert launched is not None
	qtbot.waitUntil(lambda: launched.poll() is not None, timeout=5000)
	assert station.intranet_stop.read_text(encoding="utf-8") == "SIGTERM"
	assert process.running_pid() is None


@then("le terminal a lancé bientôt Machin webserver sur la configuration de l'interface, gardé ouvert sur une erreur")
def intranet_in_terminal(interface: Context, station: Station, qtbot: QtBot) -> None:
	qtbot.waitUntil(station.terminal.exists, timeout=5000)
	arguments = station.terminal.read_text(encoding="utf-8").splitlines()
	expected = ["-e", str(control.MACHIN), "--config", str(configuration_file(interface)), "webserver", "--keep-open"]
	assert arguments == expected


SLEEPER = "import time\nwhile True:\n\ttime.sleep(1)\n"


@given(
	parsers.re(
		r"(?P<kind>un éditeur ouvert sur « (?P<file>[^»]+) »|un Machin webserver démarré une heure après l'écriture du"
		r" fichier de son PID), dont le PID est resté dans le répertoire d'état de l'intranet"
	)
)
def reused_pid(station: Station, kind: str, file: str | None) -> None:
	"""https://github.com/dascritch/machincast/issues/550"""
	command = [sys.executable, "-c", SLEEPER, str(file)]
	if file is None:
		# Lancé comme Machin webserver, mais après l'écriture du fichier : ce PID-là n'est pas le sien.
		script = station.commands.parent / process.EXECUTABLE
		script.write_text(SLEEPER, encoding="utf-8")
		command = [sys.executable, str(script)]
	station.intranet = subprocess.Popen(command)
	station.intranet_state.mkdir(parents=True, exist_ok=True)
	recorded = station.intranet_state / process.PID_FILE
	recorded.write_text(f"{station.intranet.pid}\n", encoding="utf-8")
	if file is None:
		hour_ago = time.time() - 3600
		os.utime(recorded, (hour_ago, hour_ago))
	assert process.running_pid() is None, kind


@then("ce programme tourne toujours")
def still_running(station: Station) -> None:
	assert station.intranet is not None
	assert station.intranet.poll() is None


@then(parsers.parse("une alerte de l'intranet dit bientôt « {said} » et « {saved} »"))
def intranet_alert(intranet_alerts: list[str], qtbot: QtBot, said: str, saved: str) -> None:
	qtbot.waitUntil(lambda: intranet_alerts == [f"{said}\n\n{saved}"], timeout=5000)


@then(parsers.parse("une alerte de l'intranet finit bientôt par « {end} »"))
def intranet_alert_end(intranet_alerts: list[str], qtbot: QtBot, end: str) -> None:
	qtbot.waitUntil(lambda: len(intranet_alerts) == 1, timeout=5000)
	assert intranet_alerts[0].endswith(end), intranet_alerts


@then("aucune alerte de l'intranet")
def no_intranet_alert(intranet_alerts: list[str]) -> None:
	assert intranet_alerts == []


@then("chaque systemctl a été lancé dans une session à lui, sans terminal")
def own_session(station: Station) -> None:
	"""Chef de sa session, sans terminal de contrôle : pkttyagent ne peut pas lire le terminal de l'interface
	(https://github.com/dascritch/machincast/issues/558)."""
	lines = station.systemctl.with_name(f"{station.systemctl.name}.session").read_text(encoding="utf-8").splitlines()
	assert lines != []
	for line in lines:
		session, terminal, pid = line.split()
		assert (session, terminal) == (pid, "0")


@then(parsers.parse("le terminal a lancé bientôt « {call} »"))
def terminal_call(station: Station, qtbot: QtBot, call: str) -> None:
	qtbot.waitUntil(station.terminal.exists, timeout=5000)
	assert station.terminal.read_text(encoding="utf-8").splitlines() == ["-e", *call.split()]


@when("le mot de passe est donné dans la fenêtre de terminal")
def password_in_terminal(station: Station) -> None:
	"""systemctl, dans la fenêtre de terminal, réussit : l'authentification en mode texte acceptée."""
	arguments = station.terminal.read_text(encoding="utf-8").splitlines()[1:]
	subprocess.run(arguments, check=True, env={**os.environ, "MACHINCAST_TEST_ERREUR": ""})


# ─── Le bouton du moniteur dans le cartouche (https://github.com/dascritch/machincast/issues/604) ───


@then("le cartouche montre le bouton du moniteur, aux couleurs des autres boutons, pas à celles de son fond")
def monitor_shown(interface: Context, qtbot: QtBot) -> None:
	ui = window(interface).home.ui
	qtbot.waitUntil(lambda: not ui.monitor.isHidden(), timeout=5000)
	assert not ui.monitor.autoRaise()
	frame = ui.state_frame.grab().toImage()
	button = ui.monitor.grab().toImage()
	# Le fond du cartouche, dans son coin, n'est pas celui du bouton, en son bord.
	background = frame.pixelColor(3, 3)
	assert button.pixelColor(2, button.height() // 2) != background, background.name()
	reference = QPushButton()
	assert ui.monitor.palette().color(QPalette.ColorRole.Button) == reference.palette().color(QPalette.ColorRole.Button)


@then("le cartouche ne montre pas le bouton du moniteur, inutile à l'arrêt")
def monitor_hidden(interface: Context, qtbot: QtBot) -> None:
	ui = window(interface).home.ui
	qtbot.waitUntil(ui.monitor.isHidden, timeout=5000)
