"""Adaptateur GStreamer du port des niveaux (https://github.com/dascritch/machincast/issues/1015).

Le pipeline (source ! audioconvert ! level ! fakesink) ne joue rien. Son pilote change son état hors du fil de
l'interface (machincast.listening.states), et son bus se relève sans attendre.
"""

import gi

gi.require_version("Gst", "1.0")
from gi.repository import Gst  # noqa: E402

from machincast.antenna_port import input_source, monitor_source  # noqa: E402
from machincast.audio import MONITORING, Presentation  # noqa: E402
from machincast.configuration import Audio  # noqa: E402
from machincast.i18n import _  # noqa: E402
from machincast.listening import states  # noqa: E402
from machincast.listening.level_port import INTERVAL, Listening  # noqa: E402
from machincast.listening.level_reading import Reading, reading  # noqa: E402
from machincast.unavailable import Unavailable  # noqa: E402


class GStreamerListening:
	"""L'écoute d'une source de GStreamer."""

	def __init__(self, source: Gst.Element, interval: float = INTERVAL) -> None:
		self.pipeline = Gst.Pipeline.new("moniteur-antenne")
		conversion = Gst.ElementFactory.make("audioconvert", None)
		level = Gst.ElementFactory.make("level", None)
		sink = Gst.ElementFactory.make("fakesink", None)
		assert (conversion is not None) and (level is not None) and (sink is not None)
		level.set_property("interval", round(interval * Gst.SECOND))
		level.set_property("post-messages", True)
		sink.set_property("sync", False)
		for item in (source, conversion, level, sink):
			self.pipeline.add(item)
		source.link(conversion)
		conversion.link(level)
		level.link(sink)
		self._level = level
		# Ouvrir le port peut attendre le serveur audio : son pilote l'ouvre, et la relève dit s'il ne s'ouvre pas.
		self._piloted = states.Pilot(self.pipeline)
		self._piloted.to(Gst.State.PLAYING)

	def read(self) -> list[Reading]:
		"""Vide le bus : ses relevés, ou l'erreur ou la fin qu'il annonce."""
		if self._piloted.has_failed():
			raise Unavailable(_("Unavailable: the monitoring port does not open."))
		bus = self.pipeline.get_bus()
		assert bus is not None
		readings = []
		while (message := bus.pop()) is not None:
			if message.type == Gst.MessageType.EOS:
				raise Unavailable(_("Unavailable: {text}").format(text=_("the monitoring port has closed.")))
			if message.type == Gst.MessageType.ERROR:
				error, _detail = message.parse_error()
				raise Unavailable(_("Unavailable: {text}").format(text=error.message))
			found = reading(message.get_structure())
			if (message.src == self._level) and (found is not None):
				readings.append(found)
		return readings

	def close(self) -> None:
		self._piloted.switch_off()

	def released(self, delay: float) -> bool:
		return self._piloted.released(delay)


class GStreamerLevels:
	"""Adaptateur GStreamer pour LevelPort."""

	def __init__(self, presentation: Presentation = MONITORING, interval: float = INTERVAL) -> None:
		"""Ce que l'écoute de l'antenne dit d'elle au serveur audio, et les secondes entre deux relevés."""
		self.presentation = presentation
		self.interval = interval

	def on_air(self, audio: Audio) -> Listening:
		return GStreamerListening(monitor_source(audio, self.presentation), self.interval)

	def input(self, audio: Audio, device: str) -> Listening:
		return GStreamerListening(input_source(audio, device))
