"""Test d'un flux à la demande, depuis la fiche d'un stream (https://github.com/dascritch/machincast/issues/28,
spec § 4.6).

Le flux s'écoute par un port (machincast.interface.stream_port), sans rien jouer ; ce module ne garde que les règles du
test, sans GStreamer (https://github.com/dascritch/machincast/issues/1015). Le flux répond dès qu'une seconde de son
est décodée ; il ne répond pas s'il s'arrête sur une erreur (adresse injoignable, réponse en erreur), ou si cette seconde
de son n'arrive pas dans le délai. Qui répond dit aussi le type du flux et son débit
(https://github.com/dascritch/machincast/issues/223). Le test terminé, la connexion au flux est fermée. Le test ne bloque
pas l'interface : un minuteur de Qt relève l'écoute.
"""

from datetime import timedelta

from PySide6.QtCore import QObject, QTimer, Signal

from machincast.i18n import _
from machincast.interface.stream_port import StreamFailure, StreamListening, StreamPort

DELAY = timedelta(seconds=10)
"""Au-delà, sans son, le flux ne répond pas."""
EXPECTED_SOUND = timedelta(seconds=1)
"""Son décodé qui prouve que le flux répond."""
READING = timedelta(milliseconds=100)
"""Intervalle de relève de l'écoute."""


def _milliseconds(duration: timedelta) -> int:
	return int(duration.total_seconds() * 1000)


def trial_result(*, answers: bool, detail: str) -> str:
	"""« Le flux répond : du son arrive. », ou « Le flux ne répond pas : … », pour la fiche qui a lancé l'essai."""
	if answers:
		return _("The stream answers: {detail}").format(detail=detail)
	return _("The stream does not answer: {detail}").format(detail=detail)


def describe(stream_type: str | None, bitrate: int | None) -> str:
	"""« en MPEG-1 Layer 3 (MP3) à 128 kbit/s », ce qu'on en sait."""
	fetched_type = _("of unknown type")
	if stream_type is not None:
		fetched_type = _("in {stream_type}").format(stream_type=stream_type)
	fetched_bitrate = _("at unknown bitrate")
	if bitrate is not None:
		fetched_bitrate = _("at {bitrate} kbit/s").format(bitrate=round(bitrate / 1000))
	return f"{fetched_type} {fetched_bitrate}"


class StreamTrial(QObject):
	finished = Signal(bool, str)
	"""Fin du test : le flux répond-il, et sinon pourquoi."""

	def __init__(self, parent: QObject | None = None, *, stream_port: StreamPort) -> None:
		super().__init__(parent)
		self.stream_port = stream_port
		self._listening: StreamListening | None = None
		self._reading = QTimer(self)
		self._reading.setInterval(_milliseconds(READING))
		self._reading.timeout.connect(self.read_off)
		self._limit = QTimer(self)
		self._limit.setSingleShot(True)
		self._limit.timeout.connect(self.expire)

	def ongoing(self) -> bool:
		return self._listening is not None

	def launch(self, address: str) -> None:
		"""Un seul test à la fois : la fiche n'en relance pas un tant que le précédent n'est pas terminé."""
		try:
			self._listening = self.stream_port.open(address)
		except StreamFailure as error:
			self.finished.emit(False, str(error))
			return
		self._reading.start()
		self._limit.start(_milliseconds(DELAY))

	def halt(self) -> None:
		self._reading.stop()
		self._limit.stop()
		if self._listening is not None:
			self._listening.close()
		self._listening = None

	def read_off(self) -> None:
		"""Le flux a-t-il donné assez de son, ou une erreur ? Appelé par le minuteur."""
		assert self._listening is not None
		try:
			heard = self._listening.read()
		except StreamFailure as error:
			self._finish(answers=False, detail=str(error))
			return
		if heard.sound >= EXPECTED_SOUND:
			description = describe(heard.stream_type, heard.bitrate)
			self._finish(answers=True, detail=_("sound arrives, {describe}.").format(describe=description))

	def expire(self) -> None:
		"""Le délai est passé sans assez de son."""
		self._finish(
			answers=False,
			detail=_("the sound does not arrive within {delay} s.").format(delay=int(DELAY.total_seconds())),
		)

	def _finish(self, *, answers: bool, detail: str) -> None:
		self.halt()
		self.finished.emit(answers, detail)
