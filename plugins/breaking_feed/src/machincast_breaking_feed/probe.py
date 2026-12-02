"""L'écoute du feed choisi, sans le jouer, dans la fenêtre de l'imprévu
(https://github.com/dascritch/machincast/issues/473).

Un pipeline playbin3 lit le stream du feed, avec la mémoire tampon du feed
(https://github.com/dascritch/machincast/issues/351), et le décode jusqu'à un fakesink, au rythme du temps réel : rien
ne sort sur une carte son. Un élément level mesure le niveau de chaque canal, toutes les LEVEL_INTERVAL, pour le
VU-mètre ; les messages BUFFERING de GStreamer disent le remplissage de la mémoire tampon. Un feed d'entrée audio
(https://github.com/dascritch/machincast/issues/725) s'écoute par l'entrée elle-même, comme son VU-mètre dans les
Paramètres du service (machincast.antenna_port.input_source), sans mémoire tampon. Une erreur, flux injoignable
ou qui ne répond pas, est dite telle quelle. Les changements d'état passent par un pilote, hors du fil de l'interface
(machincast.interface.states), et le bus est relevé par un minuteur de Qt.
"""

import gi

gi.require_version("Gst", "1.0")
from gi.repository import Gst  # noqa: E402
from PySide6.QtCore import QObject, QTimer, Signal  # noqa: E402

from machincast import antenna_port  # noqa: E402
from machincast.audio import PLAYER, input_device  # noqa: E402
from machincast.configuration import Audio  # noqa: E402
from machincast.interface import states  # noqa: E402

ONLY_AUDIO = 0x00000002
BUFFERING = 0x00000100
"""Drapeaux de playbin3 : l'audio seul, et la mise en mémoire tampon d'un stream."""
LEVEL_INTERVAL = 50 * Gst.MSECOND
READING = 50
"""Millisecondes entre deux relèves du bus."""
TIMEOUT = 10
"""Secondes de connexion et de réponse du flux, comme une voie de l'antenne."""


def _set_source(_player: Gst.Element, source: Gst.Element) -> None:
	"""Une source HTTP qui ne retente pas, et dont le délai de réponse est borné."""
	if hasattr(source.props, "retries"):
		source.set_property("retries", 0)
	if hasattr(source.props, "timeout"):
		source.set_property("timeout", TIMEOUT)


def _decibels(value: object) -> list[float]:
	"""Les niveaux d'un message level, un par canal."""
	found = []
	if isinstance(value, list):
		for level in value:
			found.append(float(level))
	return found


class Probe(QObject):
	"""Le niveau et la mémoire tampon d'un stream écouté sans être joué."""

	changed = Signal()
	"""Nouveaux niveaux, remplissage, ou erreur."""

	def __init__(self, parent: QObject | None = None) -> None:
		super().__init__(parent)
		Gst.init(None)
		self._pipeline: Gst.Element | None = None
		self._pilot: states.Pilot | None = None
		self.levels: list[float] = []
		self.peaks: list[float] = []
		self.filling: int | None = None
		"""Le remplissage de la mémoire tampon, en pour cent ; None avant le premier message."""
		self.buffer = 0.0
		"""La mémoire tampon, en secondes."""
		self.error: str | None = None
		self.input = False
		"""Le feed est une entrée audio : sans mémoire tampon."""
		self._reading = QTimer(self)
		self._reading.setInterval(READING)
		self._reading.timeout.connect(self._read_off)

	def listening(self) -> bool:
		return self._pipeline is not None

	def listen(self, address: str, buffer: float, audio: Audio) -> None:
		"""Écoute ce stream, ou cette entrée audio, à la place du précédent."""
		self.halt()
		self.buffer = buffer
		device = input_device(address)
		self.input = device is not None
		if device is not None:
			self._listen_input(audio, device)
			return
		player = Gst.ElementFactory.make(PLAYER, None)
		level = Gst.ElementFactory.make("level", None)
		output = Gst.ElementFactory.make("fakesink", None)
		if (player is None) or (level is None) or (output is None):
			self.error = "playbin3, level or fakesink not found"
			self.changed.emit()
			return
		level.set_property("interval", LEVEL_INTERVAL)
		level.set_property("post-messages", True)
		output.set_property("sync", True)
		player.set_property("flags", ONLY_AUDIO | BUFFERING)
		player.set_property("buffer-duration", int(buffer * Gst.SECOND))
		player.set_property("audio-filter", level)
		player.set_property("audio-sink", output)
		player.set_property("uri", address)
		player.connect("source-setup", _set_source)
		self._pipeline = player
		self._pilot = states.Pilot(player)
		self._pilot.to(Gst.State.PLAYING)
		self._reading.start()

	def _listen_input(self, audio: Audio, device: str) -> None:
		"""L'entrée audio, captée comme dans les Paramètres du service, mesurée, sans rien jouer."""
		try:
			source = antenna_port.input_source(audio, device)
		except antenna_port.Unavailable as error:
			self.error = str(error)
			self.changed.emit()
			return
		level = Gst.ElementFactory.make("level", None)
		output = Gst.ElementFactory.make("fakesink", None)
		assert (level is not None) and (output is not None)
		level.set_property("interval", LEVEL_INTERVAL)
		level.set_property("post-messages", True)
		output.set_property("sync", True)
		pipeline = Gst.Pipeline.new(None)
		for item in (source, level, output):
			pipeline.add(item)
		source.link(level)
		level.link(output)
		self._pipeline = pipeline
		self._pilot = states.Pilot(pipeline)
		self._pilot.to(Gst.State.PLAYING)
		self._reading.start()

	def halt(self) -> None:
		"""N'écoute plus rien ; les niveaux, le remplissage et l'erreur s'effacent."""
		self._reading.stop()
		if self._pilot is not None:
			self._pilot.switch_off()
		self._pipeline = None
		self._pilot = None
		self.levels = []
		self.peaks = []
		self.filling = None
		self.error = None
		self.input = False
		self.changed.emit()

	def _read_off(self) -> None:
		if self._pipeline is None:
			return
		bus = self._pipeline.get_bus()
		if bus is None:
			return
		message = bus.pop()
		while message is not None:
			self._read(message)
			message = bus.pop()
		self.changed.emit()

	def _read(self, message: Gst.Message) -> None:
		kind = message.type
		if kind == Gst.MessageType.ERROR:
			error, _debug = message.parse_error()
			self.error = str(error.message)
			self.levels = []
			self.peaks = []
		if kind == Gst.MessageType.BUFFERING:
			self.filling = message.parse_buffering()
		if kind == Gst.MessageType.ELEMENT:
			structure = message.get_structure()
			if (structure is not None) and (structure.get_name() == "level"):
				self.levels = _decibels(structure.get_value("rms"))
				self.peaks = _decibels(structure.get_value("peak"))
