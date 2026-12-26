"""Une seule interface ouverte, par compte et par fichier de configuration
(https://github.com/dascritch/machincast/issues/1111).

La première prend un nom à elle, claim() : l'adresse d'une socket abstraite de Linux, que le noyau n'accorde qu'une fois,
qui n'est pas un fichier, et qu'il rend dès que le programme s'arrête, même tué. Un second lancement trouve le nom pris :
il demande sa fenêtre à la première, qui la ramène au premier plan (Recall), et s'arrête. Il l'attend PATIENCE secondes,
le temps qu'elle finisse de s'ouvrir : à la connexion, le bureau peut en lancer deux. Sans réponse, la première est figée,
et le second lancement ouvre sa propre fenêtre.

Sous Wayland, une fenêtre ne passe devant qu'avec le jeton que le bureau donne au programme lancé d'un clic : le second
lancement le confie à la première. Sans jeton, le bureau peut refuser : la fenêtre demande alors l'attention dans la barre
des tâches.
"""

import hashlib
import logging
import os
import socket
from pathlib import Path

from PySide6.QtCore import QObject, QSocketNotifier, Qt
from PySide6.QtWidgets import QApplication, QWidget

from machincast.i18n import _

PATIENCE = 15.0
"""Secondes laissées à l'interface déjà ouverte pour répondre."""
SENDING = 1.0
"""Secondes laissées au second lancement pour envoyer son jeton, qui part aussitôt."""
TOKEN = "XDG_ACTIVATION_TOKEN"
"""La variable où le bureau donne le jeton d'activation, et où Qt le lit."""
LONGEST_TOKEN = 4096
ANSWER = b"1"

log = logging.getLogger("machincast.interface")


def _name(configuration: Path) -> str:
	"""Le même pour un lien et sa cible, et pour ce compte seulement ; l'octet nul en fait une adresse abstraite."""
	digest = hashlib.sha256(str(configuration.resolve()).encode()).hexdigest()
	return f"\0machincast-interface-{os.getuid()}-{digest}"


def claim(configuration: Path) -> socket.socket | None:
	"""La place de l'interface de cette configuration, à garder ouverte et à donner à Recall ; None si une autre l'a, et a
	ramené sa fenêtre."""
	place = socket.socket(socket.AF_UNIX)
	try:
		place.bind(_name(configuration))
	except OSError:
		if _recalled(_name(configuration)):
			place.close()
			log.info(_("interface already open with this configuration: its window comes back to the front"))
			return None
		log.warning(_("the interface already open does not answer: another one opens"))
		# Une adresse libre, que choisit le noyau.
		place.bind("")
	place.listen()
	return place


def _recalled(name: str) -> bool:
	"""L'interface qui a ce nom a-t-elle ramené sa fenêtre ?"""
	with socket.socket(socket.AF_UNIX) as asking:
		asking.settimeout(PATIENCE)
		try:
			asking.connect(name)
			asking.sendall(os.environ.get(TOKEN, "").encode() + b"\n")
			return asking.recv(1) == ANSWER
		except OSError:
			return False


class Recall(QObject):
	"""Ramène la fenêtre au premier plan à chaque autre lancement."""

	def __init__(self, place: socket.socket, window: QWidget) -> None:
		super().__init__(window)
		self.place = place
		self.window = window
		self.notifier = QSocketNotifier(place.fileno(), QSocketNotifier.Type.Read, self)
		self.notifier.activated.connect(self._answer)

	def _answer(self) -> None:
		try:
			asking, _address = self.place.accept()
			with asking:
				asking.settimeout(SENDING)
				bring_to_front(self.window, asking.recv(LONGEST_TOKEN).decode().strip())
				asking.sendall(ANSWER)
		except OSError as error:
			log.warning(_("another launch of the interface left without an answer: {error}").format(error=error))


def bring_to_front(window: QWidget, token: str) -> None:
	"""Même réduite ; le jeton ne sert qu'une fois, et ne passe pas aux programmes que lance l'interface."""
	os.environ[TOKEN] = token
	window.setWindowState(window.windowState() & ~Qt.WindowState.WindowMinimized)
	window.show()
	window.raise_()
	window.activateWindow()
	QApplication.alert(window)
	os.environ.pop(TOKEN, None)
