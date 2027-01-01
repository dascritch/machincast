"""Une source en direct, ouverte par Machin cast pour l'enregistrer (https://github.com/dascritch/machincast/issues/733).

Ce n'est pas l'antenne que l'on enregistre, mais le feed ou l'entrée audio, par une seconde connexion, ou une seconde
capture : ni le gain, ni les effets, ni les fondus de la diffusion ne s'y entendent. Le son décodé attend dans une file,
qui perd le plus ancien au-delà de KEPT secondes : un disque lent ne retient jamais la capture.
"""

from typing import cast

import gi
import numpy
from numpy.typing import NDArray

gi.require_version("Gst", "1.0")
from gi.repository import Gst  # noqa: E402

from machincast.audio import UnavailableAudioOutput, create_capture  # noqa: E402
from machincast.configuration import Audio  # noqa: E402
from machincast.devices import input_device  # noqa: E402
from machincast.shared.feed_access import Authentication  # noqa: E402
from machincast.sound_writer import raw  # noqa: E402
from machincast.stream_access import authenticate, http_status  # noqa: E402
from machincast_live_recording.texts import t  # noqa: E402

KEPT = 10
"""Secondes de son gardées, quand l'écriture ne suit plus."""
WAIT = Gst.SECOND // 5
"""Ce qu'une lecture attend au plus."""
CONNECTION_DELAY_SECONDS = 10
STREAM_SAMPLING, INPUT_SAMPLING = 44100, 48000
"""Échantillons par seconde : ceux de la plupart des streams, et des cartes son."""


class SourceLost(Exception):
	"""La source ne s'ouvre pas, ou s'est tue : le message dit pourquoi."""


def _set(_bin: Gst.Element, source: Gst.Element, authentication: Authentication | None) -> None:
	"""La source HTTP a le compte du feed, et ne retente pas seule : l'enregistrement s'en charge, dans un nouveau fichier."""
	authenticate(source, authentication)
	if hasattr(source.props, "retries"):
		source.set_property("retries", 0)
		source.set_property("timeout", CONNECTION_DELAY_SECONDS)


class LiveSource:
	def __init__(self, address: str, audio: Audio, authentication: Authentication | None) -> None:
		Gst.init(None)
		device = input_device(address)
		self.sampling = {True: STREAM_SAMPLING, False: INPUT_SAMPLING}[device is None]
		decoded = Gst.parse_bin_from_description(
			f"audioconvert ! audioresample ! {raw(self.sampling)}"
			f" ! queue leaky=downstream max-size-buffers=0 max-size-bytes=0 max-size-time={KEPT * Gst.SECOND}"
			" ! appsink name=sink sync=false max-buffers=1",
			True,
		)
		self.sink = cast(Gst.Element, decoded.get_by_name("sink"))
		self.pipeline = Gst.Pipeline.new("live-recording")
		self.pipeline.add(decoded)
		if device is None:
			self._decode(address, authentication, decoded)
		else:
			self._capture(audio, device, decoded)
		self.pipeline.set_state(Gst.State.PLAYING)

	def _decode(self, address: str, authentication: Authentication | None, decoded: Gst.Bin) -> None:
		source = cast(Gst.Element, Gst.ElementFactory.make("uridecodebin"))
		source.set_property("uri", address)
		source.connect("source-setup", _set, authentication)
		source.connect("pad-added", lambda _source, pad: pad.link(decoded.get_static_pad("sink")))
		self.pipeline.add(source)

	def _capture(self, audio: Audio, device: str, decoded: Gst.Bin) -> None:
		try:
			source = create_capture(audio, device)
		except UnavailableAudioOutput as error:
			raise SourceLost(str(error)) from error
		self.pipeline.add(source)
		source.link(decoded)

	def read(self) -> NDArray[numpy.float32] | None:
		"""Le son suivant ; None si rien n'est venu dans ce délai. Lève SourceLost."""
		sample = self.sink.emit("try-pull-sample", WAIT)
		if sample is not None:
			buffer = sample.get_buffer()
			return numpy.frombuffer(buffer.extract_dup(0, buffer.get_size()), dtype="<f4").reshape(-1, 2)
		message = self.pipeline.get_bus().pop_filtered(Gst.MessageType.ERROR | Gst.MessageType.EOS)
		if message is None:
			return None
		if message.type == Gst.MessageType.EOS:
			raise SourceLost(t("the source has ended"))
		error, debug = message.parse_error()
		raise SourceLost((http_status(debug)) or (str(error.message)))

	def close(self) -> None:
		self.pipeline.set_state(Gst.State.NULL)
