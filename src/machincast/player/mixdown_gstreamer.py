"""Adaptateur GStreamer du mixage d'un montage (https://github.com/dascritch/machincast/issues/107) : le décodage de chaque
sonore, aussi vite qu'il le peut, sans sortie audio. Le fichier s'écrit par machincast.sound_writer.
"""

from typing import cast

import gi
import numpy

gi.require_version("Gst", "1.0")
from gi.repository import Gst  # noqa: E402

from machincast.i18n import _  # noqa: E402
from machincast.player.engine import made_effects  # noqa: E402
from machincast.player.mixdown import RATE, Sound, UnreadableSound  # noqa: E402
from machincast.shared.montage import Segment  # noqa: E402
from machincast.sound_writer import raw  # noqa: E402

RAW = raw(RATE)
DECODING = (
	f"uridecodebin name=file ! audioconvert ! audioresample ! {RAW} ! volume name=gain"
	f" audioconvert name=after ! audioresample ! {RAW} ! appsink name=sink sync=false max-buffers=50"
)
GUARD_DELAY = 10 * Gst.SECOND
"""Sans rien recevoir pendant ce délai, le décodage d'un sonore est bloqué."""


def _error(pipeline: Gst.Pipeline) -> str | None:
	"""L'erreur du pipeline, s'il en a une."""
	message = pipeline.get_bus().pop_filtered(Gst.MessageType.ERROR)
	if message is None:
		return None
	return str(message.parse_error()[0].message)


class DecodedSound:
	"""La partie jouée d'un sonore, décodée au fil des demandes."""

	def __init__(self, segment: Segment) -> None:
		Gst.init(None)
		self.pipeline = cast(Gst.Pipeline, Gst.parse_launch(DECODING))
		self._named("file").set_property("uri", Gst.filename_to_uri(str(segment.path)))
		gain, after = self._named("gain"), self._named("after")
		gain.set_property("volume", 10 ** (segment.gain / 20))
		# Sans effet, un élément qui ne change rien.
		effects = (made_effects(segment.effects)) or (cast(Gst.Element, Gst.ElementFactory.make("identity")))
		self.pipeline.add(effects)
		gain.link(effects)
		effects.link(after)
		self.sink = self._named("sink")
		self.start = (segment.offset) or (0.0)
		self.pending: Sound = numpy.zeros((0, 2), dtype=numpy.float32)
		self.pipeline.set_state(Gst.State.PAUSED)
		if self.pipeline.get_state(GUARD_DELAY)[0] != Gst.StateChangeReturn.SUCCESS:
			raise self._failure()
		if segment.offset is not None:
			self.pipeline.seek_simple(
				Gst.Format.TIME, Gst.SeekFlags.FLUSH | Gst.SeekFlags.ACCURATE, round(self.start * Gst.SECOND)
			)
		self.pipeline.set_state(Gst.State.PLAYING)
		self._align()

	def _named(self, name: str) -> Gst.Element:
		return cast(Gst.Element, self.pipeline.get_by_name(name))

	def _failure(self) -> UnreadableSound:
		reason = (_error(self.pipeline)) or (_("no sound within {delay:g} s").format(delay=GUARD_DELAY / Gst.SECOND))
		self.close()
		return UnreadableSound(reason)

	def _pull(self) -> Gst.Buffer | None:
		"""Le morceau suivant ; None à la fin du fichier."""
		sample = self.sink.emit("try-pull-sample", GUARD_DELAY)
		if sample is not None:
			return cast(Gst.Buffer, sample.get_buffer())
		if not self.sink.get_property("eos"):
			raise self._failure()
		return None

	def _align(self) -> None:
		"""Le premier morceau ne commence pas toujours juste à l'instant demandé : il en dit l'écart."""
		buffer = self._pull()
		if buffer is None:
			return
		early = round((self.start - buffer.pts / Gst.SECOND) * RATE)
		late: Sound = numpy.zeros((max(-early, 0), 2), dtype=numpy.float32)
		self.pending = numpy.concatenate((late, _samples(buffer)[max(early, 0) :]))

	def read(self, frames: int) -> Sound:
		chunks, count = [self.pending], len(self.pending)
		while (count < frames) and ((buffer := self._pull()) is not None):
			chunks.append(_samples(buffer))
			count += len(chunks[-1])
		sound = numpy.concatenate(chunks)
		self.pending = sound[frames:]
		return sound[:frames]

	def close(self) -> None:
		self.pipeline.set_state(Gst.State.NULL)


def _samples(buffer: Gst.Buffer) -> Sound:
	return numpy.frombuffer(buffer.extract_dup(0, buffer.get_size()), dtype="<f4").reshape(-1, 2)


class GStreamerSounds:
	"""Adaptateur GStreamer de SoundsPort."""

	def open(self, segment: Segment) -> DecodedSound:
		return DecodedSound(segment)
