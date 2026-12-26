"""Niveau et sourdine de la carte de l'antenne, à côté du VU-mètre (https://github.com/dascritch/machincast/issues/1132).

Le VU-mètre écoute la carte avant son niveau et sa sourdine : elle peut être muette alors qu'il bouge. Avec le service de
diffusion, MachinCast règle les deux dans le PipeWire du service (machincast.service_mixer) : l'interface les relit toutes
les REREAD millisecondes tant que le VU-mètre écoute l'antenne, dans un fil à part, puisque PipeWire peut tarder à
répondre. Sans le service, ou sans réponse, level est None, et rien ne s'affiche.
"""

import contextlib
import threading
from collections.abc import Callable

from PySide6.QtCore import QObject, QTimer, Signal

from machincast import service, service_mixer
from machincast.configuration import Audio
from machincast.service_mixer import Level

REREAD = 5000
"""Millisecondes entre deux lectures."""


def service_card(audio: Audio | None) -> str | None:
	"""La carte de l'antenne au PipeWire du service ; None sans lui, ou sur une autre sortie que PipeWire."""
	if (audio is None) or (service.pipewire_socket() is None):
		return None
	output, device = audio.monitored_on_air()
	if output != "pipewire":
		return None
	return device


class CardLevel(QObject):
	"""Le niveau de la carte de l'antenne ; watched donne la carte à lire, ou None pour ne rien lire."""

	changed = Signal()
	_found = Signal(object, object)

	def __init__(self, watched: Callable[[], str | None], parent: QObject | None = None) -> None:
		super().__init__(parent)
		self.watched = watched
		self.level: Level | None = None
		self._reading = False
		self._found.connect(self._receive)
		self._timer = QTimer(self)
		self._timer.setInterval(REREAD)
		self._timer.timeout.connect(self.reread)
		self._timer.start()

	def reread(self) -> None:
		"""Lit le niveau, sans l'attendre ; une seule lecture à la fois."""
		card = self.watched()
		if card is None:
			self._note(None, None)
			return
		if not self._reading:
			self._reading = True
			threading.Thread(target=self._read, args=(card,), name="niveau de la carte", daemon=True).start()

	def _read(self, card: str) -> None:
		level = None
		with contextlib.suppress(service_mixer.Unavailable):
			level = service_mixer.level(card)
		# La fenêtre a pu se fermer entre-temps.
		with contextlib.suppress(RuntimeError):
			self._found.emit(card, level)

	def _receive(self, card: str, level: Level | None) -> None:
		self._reading = False
		self._note(card, level)

	def _note(self, card: str | None, level: Level | None) -> None:
		if (card == self.watched()) and (level != self.level):
			self.level = level
			self.changed.emit()
