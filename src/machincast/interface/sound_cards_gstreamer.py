"""Adaptateur GStreamer du port des cartes son (https://github.com/dascritch/machincast/issues/1015).

Le son de test est une sinusoïde à 1000 Hz, à -3 dB, présentée au serveur audio comme « MachinCast interface », flux « Son
de test ». Son pipeline change d'état par son pilote, jamais dans le fil de l'interface (machincast.interface.states).
"""

import socket

import gi

gi.require_version("Gst", "1.0")
from gi.repository import Gst  # noqa: E402

from machincast import audio as audio_outputs  # noqa: E402
from machincast import service  # noqa: E402
from machincast.audio import Presentation, UnavailableAudioOutput  # noqa: E402
from machincast.configuration import AudioOutput  # noqa: E402
from machincast.devices import Device  # noqa: E402
from machincast.i18n import _  # noqa: E402
from machincast.interface import states  # noqa: E402
from machincast.interface.sound_cards_port import TEST_SOUND_DURATION, PlayedSound  # noqa: E402
from machincast.unavailable import Unavailable  # noqa: E402

FREQUENCY = 1000
"""Hertz."""
LEVEL = -3.0
"""Décibels pleine échelle."""
RATE = 48000
SAMPLES_PER_BUFFER = 4800
"""Un dixième de seconde par tampon."""
TEST_SOUND = Presentation("MachinCast interface", _("Test sound"))


def sample_sound(output: AudioOutput, device: str, connection: socket.socket | None = None) -> Gst.Pipeline:
	"""Le pipeline du son de test sur la carte ; lève UnavailableAudioOutput si sa sortie ne peut pas être créée. Avec
	une connexion au PipeWire du service, sur celui-ci (https://github.com/dascritch/machincast/issues/381) : la
	connexion doit vivre jusqu'au démarrage du pipeline."""
	Gst.init(None)
	pipeline = Gst.Pipeline.new("son-de-test")
	source = Gst.ElementFactory.make("audiotestsrc", "source")
	filter_ = Gst.ElementFactory.make("capsfilter", None)
	conversion = Gst.ElementFactory.make("audioconvert", None)
	resampling = Gst.ElementFactory.make("audioresample", None)
	if (source is None) or (filter_ is None) or (conversion is None) or (resampling is None):
		raise UnavailableAudioOutput(
			_("audiotestsrc, audioconvert or audioresample not found, install gstreamer1.0-plugins-base")
		)
	source.set_property("wave", "sine")
	source.set_property("freq", float(FREQUENCY))
	source.set_property("volume", 10 ** (LEVEL / 20))
	source.set_property("samplesperbuffer", SAMPLES_PER_BUFFER)
	source.set_property("num-buffers", max(1, round(TEST_SOUND_DURATION * RATE / SAMPLES_PER_BUFFER)))
	filter_.set_property("caps", Gst.Caps.from_string(f"audio/x-raw,rate={RATE},channels=2"))
	sink = audio_outputs.create_output(output, device, presentation=TEST_SOUND)
	sink.set_name("puits")
	if connection is not None:
		sink.set_property("fd", connection.fileno())
	for item in (source, filter_, conversion, resampling, sink):
		pipeline.add(item)
	source.link(filter_)
	filter_.link(conversion)
	conversion.link(resampling)
	resampling.link(sink)
	return pipeline


class GStreamerPlayedSound:
	"""Le son de test joué par GStreamer."""

	def __init__(self, pipeline: Gst.Pipeline, connection: socket.socket | None) -> None:
		self._pipeline = pipeline
		self._connection = connection
		"""La connexion au PipeWire du service, pour une carte de l'antenne : elle vit autant que le son."""
		self._piloted = states.Pilot(pipeline)
		self._piloted.to(Gst.State.PLAYING)

	def read(self) -> bool:
		if self._piloted.has_failed():
			raise Unavailable(_("the card does not open."))
		bus = self._pipeline.get_bus()
		assert bus is not None
		message = bus.pop_filtered(Gst.MessageType.EOS | Gst.MessageType.ERROR)
		if message is None:
			return False
		if message.type == Gst.MessageType.ERROR:
			error, _detail = message.parse_error()
			raise Unavailable(str(error.message))
		return True

	def close(self) -> None:
		self._piloted.switch_off()
		_shut_down(self._connection)


def _shut_down(connection: socket.socket | None) -> None:
	if connection is not None:
		connection.close()


class GStreamerSoundCards:
	"""Adaptateur GStreamer pour SoundCardsPort."""

	def outputs(self, output: AudioOutput) -> list[Device]:
		return audio_outputs.devices(output)

	def on_air_outputs(self, output: AudioOutput) -> list[Device]:
		return audio_outputs.on_air_devices(output)

	def inputs(self, output: AudioOutput) -> list[Device]:
		return audio_outputs.input_devices(output)

	def play_test(self, output: AudioOutput, device: str, *, on_air: bool) -> PlayedSound:
		connection = None
		try:
			if (on_air) and (output == "pipewire"):
				# La carte de l'antenne est celle du PipeWire du service, s'il tourne
				# (https://github.com/dascritch/machincast/issues/381).
				connection = service.connect_pipewire()
			pipeline = sample_sound(output, device, connection)
		except (UnavailableAudioOutput, OSError) as error:
			_shut_down(connection)
			raise Unavailable(str(error)) from None
		return GStreamerPlayedSound(pipeline, connection)
