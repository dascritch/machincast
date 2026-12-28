"""Le service de diffusion, machincast.service (https://github.com/dascritch/machincast/issues/22).

Installé sur demande par install.sh --service, il fait tourner Machin player sous son propre compte, machincast, avec
son PipeWire (https://github.com/dascritch/machincast/issues/381). Ce module dit son nom et son état, que lit systemctl
sans aucun droit particulier, et où joindre son PipeWire ; l'interface le pilote
(machincast.interface.control, https://github.com/dascritch/machincast/issues/25), et machincast.installation rédige
son unité et sa règle polkit.
"""

import contextlib
import os
import socket
import subprocess
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

ACCOUNT = "machincast"
"""Le compte système du service de diffusion, et son groupe (https://github.com/dascritch/machincast/issues/381) : les
mêmes noms dans install.sh."""
ACCOUNT_ENVIRONMENT = "MACHINCAST_SERVICE_ACCOUNT"
"""La variable d'environnement qui le remplace : les scénarios éprouvent la lecture avec un autre compte."""
UNIT = "machincast.service"
"""L'unité systemd du service de lecture, celle que suit « Machin logs » : le même nom dans bin/Machin."""
SERVICE_SETTINGS_ACTION = "org.machincast.service-settings"
"""L'action polkit qui ouvre les paramètres du service au réglage, avec le mot de passe d'un administrateur
(https://github.com/dascritch/machincast/issues/603)."""
REVEAL_SECRET_ACTION = "org.machincast.reveal-secret"
"""L'action polkit qui révèle un secret de la base, comme le mot de passe d'un stream, avec le mot de passe de la
session (https://github.com/dascritch/machincast/issues/797)."""
TASKS_UNIT = "machincast-tasks.service"
"""L'unité des tâches régulières, Machin tasks (https://github.com/dascritch/machincast/issues/455) : les mêmes noms
dans install.sh."""
TASKS_TIMER = "machincast-tasks.timer"
TASKS_TIMER_FILE = Path("/etc/systemd/system") / TASKS_TIMER
"""Le minuteur des tâches régulières, installé par install.sh --service, sauf avec --no-timers."""
INDEXING_UNIT = "machincast-indexing.service"
CAST_UNIT = "machincast-cast.service"
"""Machin cast, qui suit l'antenne pour les plugins d'envoi (https://github.com/dascritch/machincast/issues/1122) : le même nom dans
install.sh et bin/Machin."""
INTRANET_UNIT = "machincast-webserver.service"
"""Le serveur intranet (https://github.com/dascritch/machincast/issues/538) : le même nom dans install.sh."""
INTRANET_UNIT_FILE = Path("/etc/systemd/system") / INTRANET_UNIT
"""Le serveur intranet installé en service : la production
(https://github.com/dascritch/machincast/issues/549, https://github.com/dascritch/machincast/issues/600)."""
"""L'unité de l'indexation rapide, toutes les heures (https://github.com/dascritch/machincast/issues/455)."""
INDEXING_TIMER = "machincast-indexing.timer"
NOTIFICATION_ENVIRONMENT = "NOTIFY_SOCKET"
"""La variable d'environnement où systemd donne à un service l'adresse de sa socket ; absente hors d'un service."""
LIFE_SIGN = 5.0
"""Secondes entre deux signes de vie ; systemd relance le service après WatchdogSec secondes sans en recevoir."""
DELAY = 5
"""Secondes laissées à systemctl pour dire l'état du service."""
RUNTIME = Path("/run/machincast")
"""Le répertoire d'exécution du service (https://github.com/dascritch/machincast/issues/381), au groupe machincast :
la socket de son PipeWire et sa socket d'état. tmpfiles.d le recrée à chaque démarrage du poste."""
RUNTIME_ENVIRONMENT = "MACHINCAST_SERVICE_RUNTIME"
"""La variable d'environnement qui le remplace : les scénarios n'atteignent jamais le service du poste."""
INTRANET_ACCOUNT = "machincast-webserver"
"""Le compte système du serveur intranet, et son groupe, distinct de celui du service de diffusion et hors de son
groupe (https://github.com/dascritch/machincast/issues/549) : les mêmes noms dans install.sh."""
INTRANET_RUNTIME = Path("/run/machincast-webserver")
"""Le répertoire de la socket que Machin player réserve au serveur intranet, au compte du service et au groupe
machincast-webserver (2750) : tmpfiles.d le recrée à chaque démarrage du poste."""
INTRANET_RUNTIME_ENVIRONMENT = "MACHINCAST_INTRANET_RUNTIME"
"""La variable d'environnement qui le remplace, pour les scénarios."""
NGINX_UNIT = "machincast-nginx.service"
"""nginx, devant le serveur intranet (https://github.com/dascritch/machincast/issues/1183) : le même nom dans install.sh.
Il démarre, redémarre et s'arrête avec INTRANET_UNIT."""
NGINX_ACCOUNT = "machincast-nginx"
"""Le compte système de nginx, et son groupe : les mêmes noms dans install.sh."""
SYSTEM_NGINX_UNIT = "nginx.service"
SYSTEM_NGINX_GROUP = "www-data"
"""Le nginx du poste, et le groupe de ses processus, sur Ubuntu : il sert l'intranet si intranet.system_nginx le dit."""
WEB_RUNTIME = Path("/run/machincast-web")
"""Le répertoire de la socket par où nginx joint Machin webserver, au compte de l'un et au groupe de l'autre (2750) :
tmpfiles.d le recrée à chaque démarrage du poste."""
WEB_RUNTIME_ENVIRONMENT = "MACHINCAST_WEB_RUNTIME"
"""La variable d'environnement qui le remplace, pour les scénarios."""
WEB_SOCKET = "webserver.sock"
PIPEWIRE_SOCKET = "pipewire-0"


def account() -> str:
	"""Le compte du service : celui de ACCOUNT_ENVIRONMENT, sinon ACCOUNT."""
	return (os.environ.get(ACCOUNT_ENVIRONMENT)) or (ACCOUNT)


def runtime() -> Path:
	"""Le répertoire d'exécution du service : celui de RUNTIME_ENVIRONMENT, sinon RUNTIME."""
	value = os.environ.get(RUNTIME_ENVIRONMENT)
	if value:
		return Path(value)
	return RUNTIME


def intranet_runtime() -> Path:
	"""Le répertoire de la socket de l'intranet : celui de INTRANET_RUNTIME_ENVIRONMENT, sinon INTRANET_RUNTIME."""
	value = os.environ.get(INTRANET_RUNTIME_ENVIRONMENT)
	if value:
		return Path(value)
	return INTRANET_RUNTIME


def web_socket(*, system_nginx: bool) -> Path:
	"""La socket de Machin webserver, dans le répertoire que seul ouvre le nginx choisi : celui de MachinCast, ou celui du
	poste."""
	directory = Path((os.environ.get(WEB_RUNTIME_ENVIRONMENT)) or (WEB_RUNTIME))
	if system_nginx:
		directory = system_web_runtime(directory)
	return directory / WEB_SOCKET


def system_web_runtime(directory: Path = WEB_RUNTIME) -> Path:
	"""Le répertoire de la socket pour le nginx du poste, à côté de celui du nginx de MachinCast."""
	return directory.with_name(f"{directory.name}-system")


def shared_runtime() -> bool:
	"""Vrai si le répertoire d'exécution du service existe et que ce compte y écrit : le service, ou un compte de son
	groupe."""
	directory = runtime()
	return (directory.is_dir()) and (os.access(directory, os.W_OK | os.X_OK))


def pipewire_socket() -> Path | None:
	"""La socket du PipeWire du service, s'il tourne ; None sinon."""
	path = runtime() / PIPEWIRE_SOCKET
	if path.is_socket():
		return path
	return None


def connect_pipewire() -> socket.socket | None:
	"""Une connexion au PipeWire du service, pour un élément GStreamer (sa propriété fd) ; None sans PipeWire du
	service. Lève OSError s'il tourne mais ne se joint pas : un compte hors du groupe machincast, ou qui n'a pas rouvert
	sa session depuis qu'il y est entré."""
	path = pipewire_socket()
	if path is None:
		return None
	connection = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
	try:
		connection.connect(str(path))
	except OSError:
		connection.close()
		raise
	return connection


class LifeSign:
	"""Le signe de vie que la diffusion donne à systemd, à chacun de ses pas (https://github.com/dascritch/machincast/issues/1131) : figée, elle n'en
	donne plus, et systemd la tue et la relance. Rien hors du service."""

	def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
		self.address = os.environ.get(NOTIFICATION_ENVIRONMENT, "")
		self.clock = clock
		self.given_at: float | None = None

	def __call__(self) -> None:
		now = self.clock()
		if (self.address == "") or ((self.given_at is not None) and (now - self.given_at < LIFE_SIGN)):
			return
		self.given_at = now
		with contextlib.suppress(OSError), socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as notification:
			# « @ » : l'adresse d'une socket abstraite.
			notification.sendto(b"WATCHDOG=1", self.address.replace("@", "\0", 1))


@dataclass(frozen=True)
class ServiceState:
	installed: bool
	active: str
	"""ActiveState de systemd : « active », « inactive », « failed », « activating »…"""

	@property
	def running(self) -> bool:
		return self.active == "active"


ABSENT = ServiceState(installed=False, active="inactive")


def read_state() -> ServiceState:
	"""L'état du service, d'après systemctl ; absent si systemctl manque, échoue ou ne connaît pas l'unité."""
	try:
		output = subprocess.run(
			["systemctl", "show", UNIT, "--property=LoadState,ActiveState"],
			capture_output=True,
			text=True,
			timeout=DELAY,
			check=False,
		)
	except (OSError, subprocess.TimeoutExpired):
		return ABSENT
	# Sans systemd, ou sans l'unité, systemctl ne dit rien sur sa sortie standard : le service est absent.
	line_list = []
	for line in output.stdout.splitlines():
		if "=" in line:
			line_list.append(line.split("=", 1))
	properties = dict(line_list)
	if properties.get("LoadState") != "loaded":
		return ABSENT
	return ServiceState(installed=True, active=properties.get("ActiveState", "inactive"))


@dataclass(frozen=True)
class Startup:
	"""Ce que devient le service après « systemctl start » (https://github.com/dascritch/machincast/issues/376) :
	systemctl réussit dès que Machin player est lancé, même s'il s'arrête aussitôt."""

	active: str
	"""ActiveState : « active », « activating », « failed », « inactive »…"""
	sub: str
	"""SubState : « running », « auto-restart » quand systemd s'apprête à le relancer…"""
	result: str
	"""Result : « success », « exit-code », « signal »…"""
	code: int | None
	"""ExecMainStatus : le code de sortie du dernier Machin player, None tant qu'il n'est pas sorti."""

	@property
	def running(self) -> bool:
		return (self.active == "active") and (self.sub == "running")

	@property
	def stopped(self) -> bool:
		"""Machin player est sorti : en échec, arrêté, ou relancé par systemd après un échec."""
		return (self.active in ("failed", "inactive")) or (self.sub == "auto-restart")


def invocation(unit: str = UNIT) -> str:
	"""L'identifiant du dernier démarrage de l'unité, que chaque démarrage change ; vide si systemctl ne le dit pas
	(https://github.com/dascritch/machincast/issues/558)."""
	try:
		shown = subprocess.run(
			["systemctl", "show", unit, "--property=InvocationID"],
			capture_output=True,
			text=True,
			timeout=DELAY,
			check=False,
		)
	except (OSError, subprocess.SubprocessError):
		return ""
	for line in shown.stdout.splitlines():
		key, _separator, value = line.partition("=")
		if key == "InvocationID":
			return value.strip()
	return ""


def read_startup(unit: str = UNIT) -> Startup:
	"""L'état du service, ou d'une autre unité, et le code de sortie de son dernier programme, d'après systemctl ;
	arrêté si systemctl manque ou échoue."""
	try:
		output = subprocess.run(
			["systemctl", "show", unit, "--property=ActiveState,SubState,Result,ExecMainStatus"],
			capture_output=True,
			text=True,
			timeout=DELAY,
			check=False,
		)
	except (OSError, subprocess.TimeoutExpired):
		return Startup(active="inactive", sub="dead", result="", code=None)
	line_list = []
	for line in output.stdout.splitlines():
		if "=" in line:
			line_list.append(line.split("=", 1))
	properties = dict(line_list)
	code = None
	if properties.get("ExecMainStatus", "").isdigit():
		code = int(properties["ExecMainStatus"])
	return Startup(
		active=properties.get("ActiveState", "inactive"),
		sub=properties.get("SubState", ""),
		result=properties.get("Result", ""),
		code=code,
	)


JOURNAL_LINES = 5
"""Les dernières lignes du journal du service montrées après un démarrage manqué."""


def journal(since: datetime, lines: int = JOURNAL_LINES, unit: str = UNIT) -> list[str]:
	"""Les dernières lignes du journal du service depuis cet instant ; aucune si journalctl
	manque, échoue, ou si le compte ne peut pas le lire (groupe systemd-journal, que donne install.sh)."""
	try:
		output = subprocess.run(
			[
				"journalctl",
				f"--unit={unit}",
				f"--since=@{int(since.timestamp())}",
				f"--lines={lines}",
				"--output=cat",
				"--no-pager",
				"--quiet",
			],
			capture_output=True,
			text=True,
			timeout=DELAY,
			check=False,
		)
	except (OSError, subprocess.TimeoutExpired):
		return []
	if output.returncode != 0:
		return []
	journal = []
	for line in output.stdout.splitlines():
		if line.strip():
			journal.append(line)
	return journal


def timers_installed(path: Path = TASKS_TIMER_FILE) -> bool:
	"""Vrai si install.sh --service a installé les minuteurs des tâches : l'heure de la tâche quotidienne se règle
	alors dans l'interface (https://github.com/dascritch/machincast/issues/455)."""
	return path.exists()
