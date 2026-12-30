"""Allumer et éteindre le serveur intranet depuis les paramètres du service
(https://github.com/dascritch/machincast/issues/538, https://github.com/dascritch/machincast/issues/544).

La page « Intranet » écrit intranet.enabled, port et validation dans machincast.toml ; un plugin de Machin webserver
coché ou décoché, l'intranet allumé, vaut comme un nouveau réglage (https://github.com/dascritch/machincast/issues/999).
Puis :

- avec le service installé (install.sh --service), l'unité machincast-webserver.service les prend aussitôt :
  systemctl restart pour l'allumer, ou pour qu'il prenne un nouveau réglage, systemctl stop pour l'éteindre ; la règle
  polkit demande le mot de passe d'un administrateur. systemctl réussit dès que Machin webserver est lancé : l'unité
  est suivie quelques secondes, comme celle de Machin player (https://github.com/dascritch/machincast/issues/376), et
  « allumé » ne s'annonce que si elle tourne encore, et nginx, qui la suit, avec elle
  (https://github.com/dascritch/machincast/issues/1183) ; sinon, le code de sortie et la fin du journal de celle qui
  s'est arrêtée ;
- sans le service, Machin webserver se lance dans un terminal, comme la diffusion d'essai, sur la configuration de
  l'interface, et l'y garde ouvert s'il s'arrête sur une erreur ; il s'arrête par SIGTERM, comme Ctrl-C, retrouvé par
  le PID qu'il note (machincast.webserver.process). Un nouveau réglage l'arrête, puis le relance.
"""

import os
import signal
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QObject, QProcess, QTimer, Signal

from machincast import service
from machincast.clock import Clock, SystemClock
from machincast.i18n import _
from machincast.interface import control
from machincast.service import INTRANET_UNIT, INTRANET_UNIT_FILE, NGINX_UNIT
from machincast.webserver import network, process

UNIT_FILE = INTRANET_UNIT_FILE
SWITCHED_ON = _("Intranet server switched on: {addresses}")
SWITCHED_OFF = _("Intranet server switched off.")
STARTING = _("Intranet server starting…")
NOT_SWITCHED = _("Intranet server unchanged: systemctl said “{said}”.")
SAVED_ON = _("The setting is saved: the intranet server will start with the computer.")
SAVED_OFF = _("The setting is saved: the intranet server will not start with the computer any more.")
SAVED = {"restart": [SAVED_ON], "stop": [SAVED_OFF]}
"""Ce qu'ajoute l'alerte d'un échec, selon ce qu'a demandé l'interface
(https://github.com/dascritch/machincast/issues/558)."""
IN_TERMINAL = _("No password dialog in this session: the password is asked in a terminal window.")
NO_ANSWER = _("Intranet server unchanged: no authentication in the terminal window.")
NO_AUTHENTICATION = _(
	"Intranet server unchanged: no way to ask for the password in this session; run “sudo systemctl {verb} {unit}”."
)
NOT_STARTED = _("Intranet server not started: {program} stopped, exit code {code}.")
NOT_STARTED_WITHOUT_CODE = _("Intranet server not started: {program} stopped.")
PROGRAMS = {INTRANET_UNIT: "Machin webserver", NGINX_UNIT: "nginx"}
LAST_LINES = {INTRANET_UNIT: 1, NGINX_UNIT: 2}
"""Ce qui dit pourquoi, à la fin du journal : nginx donne sa raison juste avant de dire qu'il renonce."""
CODES = {
	2: _("Its configuration is invalid."),
	3: _("The nginx of the computer does not serve the intranet: it must be running, and the port must be free."),
	process.DISABLED_CODE: _(
		"It is switched off, or its “API” plugin is not enabled, in machincast.toml of the MachinCast directory, which "
		"the service reads."
	),
	127: _("A program is missing: after an update of MachinCast, run ./install.sh again, which updates the service."),
}
"""Ce que veut dire le code de sortie de Machin webserver, de Machin qui le lance, ou du lancement de nginx."""
LAUNCHED = _("Machin webserver launched in a terminal, in test mode under your account: {addresses}")
TEST_MODE = _(
	"Test mode: without the broadcast service, Machin webserver runs under your account and only answers this computer; "
	"to open the intranet to the other computers of the radio, install the service (./install.sh --service)."
)
"""Ce que dit la page « Intranet » des paramètres sans le service (https://github.com/dascritch/machincast/issues/549) :
la documentation de la sécurité dit ce qui diffère (doc/fr/administration/securite.md)."""
WITHOUT_TERMINAL = _("No terminal found (konsole, x-terminal-emulator): run Machin webserver by hand.")
STILL_RUNNING = _("Machin webserver still running (PID {pid}): stop it in its terminal, with Ctrl-C.")
STOP_WINDOW = 10.0
"""Secondes pour que Machin webserver, lancé sans le service, s'arrête à SIGTERM."""
STOP_STEP = 0.1
"""Secondes entre deux regards sur son PID pendant cette attente."""


def service_installed() -> bool:
	"""L'unité du serveur intranet est installée : il tourne sous son propre compte, cloisonné."""
	return UNIT_FILE.exists()


def reachable_at(address: str, port: int) -> list[str]:
	"""Les adresses à donner aux autres postes, avec le service ; sans lui, celle du poste pour lui-même
	(https://github.com/dascritch/machincast/issues/1183)."""
	if service_installed():
		return network.to_give(address, port)
	return [network.local(port)]


RUNNING = _("Intranet server: running.")
STOPPED = _("Intranet server: stopped.")
"""L'état réel du serveur, à côté de la case de son réglage (https://github.com/dascritch/machincast/issues/558)."""


def startup() -> tuple[str, service.Startup]:
	"""L'état de l'intranet installé en service, et l'unité dont il dépend : Machin webserver, ou, s'il tourne, nginx,
	sans qui rien ne répond au réseau (https://github.com/dascritch/machincast/issues/1183)."""
	found = service.read_startup(INTRANET_UNIT)
	if not found.running:
		return INTRANET_UNIT, found
	return NGINX_UNIT, service.read_startup(NGINX_UNIT)


def running() -> bool:
	"""Le serveur intranet répond : ses unités, avec le service ; sinon, le Machin webserver du compte."""
	if service_installed():
		return startup()[1].running
	return process.running_pid() is not None


def command(configuration: Path | None) -> list[str]:
	"""Machin webserver, sur la configuration de l'interface, son terminal gardé ouvert sur une erreur."""
	called = [str(control.MACHIN)]
	if configuration is not None:
		called += ["--config", str(configuration)]
	return [*called, "webserver", "--keep-open"]


class IntranetSwitch(QObject):
	announced = Signal(str)
	"""Ce qu'il advient du serveur, pour la barre d'état."""
	alerted = Signal(str)
	"""Un échec, pour une boîte d'alerte : le serveur ne tourne pas comme le dit le réglage
	(https://github.com/dascritch/machincast/issues/558)."""

	def __init__(
		self,
		parent: QObject | None = None,
		unit_file: Path | None = None,
		configuration: Path | None = None,
		clock: Clock | None = None,
	) -> None:
		super().__init__(parent)
		self.unit_file = unit_file
		self.configuration = configuration
		self.clock = (clock) or (SystemClock())
		self.processes: list[QProcess] = []

	def apply(self, *, enabled: bool, addresses: list[str]) -> None:
		"""Rallume ou éteint le serveur, sans attendre : l'authentification peut prendre du temps."""
		if not ((self.unit_file) or (UNIT_FILE)).exists():
			# Après ce qu'annoncent les paramètres enregistrés, qui viennent juste ensuite.
			QTimer.singleShot(0, self, lambda: self._by_hand(enabled=enabled, addresses=addresses))
			return
		verb = "stop"
		if enabled:
			verb = "restart"
		started_at = self.clock.now()
		launched = control.systemctl(self, [verb, INTRANET_UNIT])
		self.processes.append(launched)
		launched.finished.connect(lambda code, _status: self._end(launched, code, verb, addresses, started_at))
		launched.start()

	def _alert(self, said: str, saved: list[str]) -> None:
		"""Dans la barre d'état, et dans une boîte d'alerte, avec ce que devient le réglage enregistré."""
		self.announced.emit(said)
		self.alerted.emit("\n\n".join([said, *saved]))

	def _end(self, launched: QProcess, code: int, verb: str, addresses: list[str], started_at: datetime) -> None:
		self.processes.remove(launched)
		if code != 0:
			said = bytes(launched.readAllStandardError().data()).decode("utf-8", "replace").strip()
			if control.without_agent(said):
				self._in_terminal(verb, addresses, started_at)
				return
			self._alert(NOT_SWITCHED.format(said=said), SAVED[verb])
			return
		self._done(verb, addresses, started_at)

	def _done(self, verb: str, addresses: list[str], started_at: datetime) -> None:
		if verb == "stop":
			self.announced.emit(SWITCHED_OFF)
			return
		self.announced.emit(STARTING)
		self._look_again(round(control.STARTUP_WINDOW / control.STARTUP_STEP), addresses, started_at)

	def _in_terminal(self, verb: str, addresses: list[str], started_at: datetime) -> None:
		"""Sans agent graphique (ssh -X, su) : la même commande dans une fenêtre de terminal, où systemctl demande le
		mot de passe ; l'unité suivie jusqu'à ce qu'elle change, ou que le délai passe."""
		before = service.invocation(INTRANET_UNIT)
		if not control.authenticate_in_terminal([verb, INTRANET_UNIT]):
			self._alert(NO_AUTHENTICATION.format(verb=verb, unit=INTRANET_UNIT), SAVED[verb])
			return
		self.announced.emit(IN_TERMINAL)
		remaining = round(control.AUTHENTICATION_WINDOW / control.STARTUP_STEP)
		self._watch(remaining, before, verb, addresses, started_at)

	def _watch(self, remaining: int, before: str, verb: str, addresses: list[str], started_at: datetime) -> None:
		"""Un redémarrage se voit à un nouveau démarrage de l'unité ; un arrêt, à l'unité arrêtée."""
		startup = service.read_startup(INTRANET_UNIT)
		changed = (verb == "stop") and (not startup.running)
		if verb == "restart":
			changed = service.invocation(INTRANET_UNIT) not in ("", before)
		if changed:
			self._done(verb, addresses, started_at)
			return
		if remaining <= 0:
			self._alert(NO_ANSWER, SAVED[verb])
			return
		# Rattachée à l'objet : elle ne part pas s'il est détruit entre-temps.
		QTimer.singleShot(
			int(control.STARTUP_STEP * 1000),
			self,
			lambda: self._watch(remaining - 1, before, verb, addresses, started_at),
		)

	def _follow(self, remaining: int, addresses: list[str], started_at: datetime) -> None:
		"""Relit l'état des unités, encore remaining fois, une fois par control.STARTUP_STEP."""
		unit, found = startup()
		if (found.stopped) or ((remaining <= 0) and (not found.running)):
			self._not_started(unit, found, started_at)
			return
		if remaining <= 0:
			self.announced.emit(SWITCHED_ON.format(addresses=", ".join(addresses)))
			return
		self._look_again(remaining - 1, addresses, started_at)

	def _look_again(self, remaining: int, addresses: list[str], started_at: datetime) -> None:
		"""Jamais aussitôt : systemd ne lance nginx qu'une fois Machin webserver lancé."""
		QTimer.singleShot(
			int(control.STARTUP_STEP * 1000), self, lambda: self._follow(remaining, addresses, started_at)
		)

	def _not_started(self, unit: str, found: service.Startup, started_at: datetime) -> None:
		parts = [NOT_STARTED_WITHOUT_CODE.format(program=PROGRAMS[unit])]
		if (found.code is not None) and (found.code != 0):
			parts = [NOT_STARTED.format(program=PROGRAMS[unit], code=found.code)]
		meaning = CODES.get((found.code) or (0))
		if meaning is not None:
			parts.append(meaning)
		# La fin de son journal dit le plus souvent pourquoi.
		lines = LAST_LINES[unit]
		parts.extend(service.journal(started_at, lines, unit)[-lines:])
		# Avec ce code, ses réglages l'empêchent aussi de démarrer avec le poste
		# (https://github.com/dascritch/machincast/issues/999).
		saved = {True: [], False: SAVED["restart"]}[found.code == process.DISABLED_CODE]
		self._alert(" ".join(parts), saved)

	def _by_hand(self, *, enabled: bool, addresses: list[str]) -> None:
		"""Sans le service : arrête celui qui tourne, puis le relance s'il est allumé."""
		pid = process.running_pid()
		if pid is None:
			self._after_stop(enabled=enabled, addresses=addresses)
			return
		try:
			os.kill(pid, signal.SIGTERM)
		except OSError:
			self._after_stop(enabled=enabled, addresses=addresses)
			return
		self._wait(pid, round(STOP_WINDOW / STOP_STEP), enabled=enabled, addresses=addresses)

	def _wait(self, pid: int, remaining: int, *, enabled: bool, addresses: list[str]) -> None:
		"""Attend que Machin webserver s'arrête, encore remaining fois, une fois par STOP_STEP."""
		if process.running_pid() is None:
			self._after_stop(enabled=enabled, addresses=addresses)
			return
		if remaining <= 0:
			self.announced.emit(STILL_RUNNING.format(pid=pid))
			return
		QTimer.singleShot(
			int(STOP_STEP * 1000), self, lambda: self._wait(pid, remaining - 1, enabled=enabled, addresses=addresses)
		)

	def _after_stop(self, *, enabled: bool, addresses: list[str]) -> None:
		if not enabled:
			self.announced.emit(SWITCHED_OFF)
			return
		if control.open_terminal(command(self.configuration)):
			self.announced.emit(LAUNCHED.format(addresses=", ".join(addresses)))
			return
		self.announced.emit(WITHOUT_TERMINAL)
