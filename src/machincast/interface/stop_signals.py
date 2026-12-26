"""Ctrl-C et SIGTERM ferment l'interface comme sa croix (https://github.com/dascritch/machincast/issues/1117) : une fiche
modifiée pose sa question, et peut refuser.

Python n'appelle les siens qu'entre deux instructions, et Qt n'en exécute aucune tant que rien ne se passe à l'écran :
Python écrit donc le numéro du signal dans une socket (signal.set_wakeup_fd), que Qt surveille.
"""

import logging
import signal
import socket
from collections.abc import Iterator
from contextlib import contextmanager

from PySide6.QtCore import QSocketNotifier
from PySide6.QtWidgets import QApplication, QWidget

from machincast.i18n import _

SIGNALS = (signal.SIGINT, signal.SIGTERM)
SEVERAL = 64
"""Octets lus d'un coup : plusieurs signaux arrivés ensemble ne font qu'une demande."""

log = logging.getLogger("machincast.interface")


@contextmanager
def heeded(window: QWidget) -> Iterator[None]:
	"""Le temps du bloc, un signal demande à la fenêtre de se fermer ; ensuite, il reprend son effet d'avant."""
	reading, writing = socket.socketpair()
	with reading, writing:
		writing.setblocking(False)
		notifier = QSocketNotifier(reading.fileno(), QSocketNotifier.Type.Read)
		notifier.activated.connect(lambda: _close(window, reading))
		before = {number: signal.signal(number, lambda *_received: None) for number in SIGNALS}
		signal.set_wakeup_fd(writing.fileno())
		try:
			yield
		finally:
			signal.set_wakeup_fd(-1)
			for number, handler in before.items():
				signal.signal(number, handler)
			notifier.setEnabled(False)


def _close(window: QWidget, reading: socket.socket) -> None:
	reading.recv(SEVERAL)
	dialog = QApplication.activeModalWidget()
	if dialog is None:
		window.close()
		return
	log.warning(_("stop requested: the interface waits for the answer to the open dialog box"))
	QApplication.alert(dialog)
