"""Adaptateur GStreamer du port du test d'un flux (https://github.com/dascritch/machincast/issues/1015).

GStreamer se connecte à l'adresse et décode le flux, sans rien jouer. Il lit le type du flux et son débit dans les tags
qu'il trouve en le décodant (https://github.com/dascritch/machincast/issues/223).
"""

from datetime import timedelta

import gi

gi.require_version("Gst", "1.0")
from gi.repository import Gst  # noqa: E402

from machincast.i18n import _  # noqa: E402
from machincast.interface import states  # noqa: E402
from machincast.interface.stream_port import Heard, StreamFailure, StreamListening  # noqa: E402


class GStreamerStream:
	"""L'écoute d'un flux par GStreamer."""

	def __init__(self, address: str) -> None:
		pipeline = Gst.parse_launch(
			"uridecodebin name=source ! audioconvert ! fakesink name=sortie sync=false signal-handoffs=true"
		)
		assert isinstance(pipeline, Gst.Pipeline)
		source, output = pipeline.get_by_name("source"), pipeline.get_by_name("sortie")
		assert (source is not None) and (output is not None)
		source.set_property("uri", address)
		output.connect("handoff", self._received)
		self._sound = 0
		"""Son décodé, en nanosecondes."""
		self._type: str | None = None
		self._bitrate: int | None = None
		self._pipeline = pipeline
		self._piloted = states.Pilot(pipeline)
		self._piloted.to(Gst.State.PLAYING)

	def read(self) -> Heard:
		"""Les tags arrivés, ou l'erreur, et le son décodé jusqu'ici."""
		bus = self._pipeline.get_bus()
		# pop_filtered jette les messages d'autres types : les tags et les erreurs se lisent ensemble.
		while (message := bus.pop_filtered(Gst.MessageType.TAG | Gst.MessageType.ERROR)) is not None:
			if message.type != Gst.MessageType.TAG:
				error, _detail = message.parse_error()
				raise StreamFailure(f"{error.message.rstrip('.')}.")
			self._read_tags(message.parse_tag())
		return Heard(timedelta(seconds=self._sound / Gst.SECOND), self._type, self._bitrate)

	def close(self) -> None:
		self._piloted.switch_off()

	def _received(self, _output: Gst.Element, buffer: Gst.Buffer, _pad: Gst.Pad) -> None:
		"""Appelé dans un fil de GStreamer : il ne fait que compter."""
		self._sound += buffer.duration

	def _read_tags(self, tags: Gst.TagList) -> None:
		found, codec = tags.get_string(Gst.TAG_AUDIO_CODEC)
		if found:
			self._type = codec
		found, nominal = tags.get_uint(Gst.TAG_NOMINAL_BITRATE)
		if (found) and (nominal > 0):
			self._bitrate = nominal
			return
		found, measure = tags.get_uint(Gst.TAG_BITRATE)
		if (found) and (measure > 0) and (self._bitrate is None):
			self._bitrate = measure


class GStreamerStreams:
	"""Adaptateur GStreamer pour StreamPort."""

	def open(self, address: str) -> StreamListening:
		Gst.init(None)
		if not Gst.uri_is_valid(address):
			raise StreamFailure(_("“{address}” is not an address.").format(address=address))
		return GStreamerStream(address)
