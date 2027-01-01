"""Adaptateurs GStreamer du mixage d'un montage (https://github.com/dascritch/machincast/issues/107) : le décodage de chaque
sonore, et l'encodage du fichier exporté. Aucun n'ouvre de sortie audio, et chacun va aussi vite qu'il le peut.
"""

from pathlib import Path
from typing import cast

import gi
import numpy

gi.require_version("Gst", "1.0")
from gi.repository import GLib, Gst  # noqa: E402

from machincast.i18n import _  # noqa: E402
from machincast.player.engine import made_effects  # noqa: E402
from machincast.player.mixdown import RATE, ExportFailed, Sound, UnreadableSound  # noqa: E402
from machincast.shared.montage import Segment  # noqa: E402

RAW = f"audio/x-raw,format=F32LE,layout=interleaved,rate={RATE},channels=2"
DECODING = (
	f"uridecodebin name=file ! audioconvert ! audioresample ! {RAW} ! volume name=gain"
	f" audioconvert name=after ! audioresample ! {RAW} ! appsink name=sink sync=false max-buffers=50"
)
FRAME_SIZE = 8
"""Octets d'un échantillon stéréo."""
GUARD_DELAY = 10 * Gst.SECOND
"""Sans rien recevoir pendant ce délai, le décodage d'un sonore est bloqué."""
FINISHING_DELAY = 60 * Gst.SECOND
"""Ce que l'encodeur a pour finir son fichier, quand il a reçu tout le son."""
PENDING = 5 * RATE * FRAME_SIZE
"""Octets que l'encodeur garde en attente, cinq secondes : au-delà, le mixage l'attend."""
PAUSE = Gst.SECOND // 50

ENCODERS = {
	".ogg": "vorbisenc quality={quality} ! oggmux",
	".mp3": "lamemp3enc target=quality quality={quality} ! xingmux",
	".m4a": "voaacenc bitrate={quality} ! aacparse ! mp4mux",
}
QUALITIES: dict[str, dict[int, float]] = {
	".ogg": {96: 0.2, 128: 0.4, 160: 0.5, 192: 0.6, 256: 0.8},
	".mp3": {96: 7, 128: 5, 160: 4, 192: 2, 256: 0},
	".m4a": {96: 96000, 128: 128000, 160: 160000, 192: 192000, 256: 256000},
}
"""Le réglage de chaque encodeur pour un débit moyen, en kb/s : la qualité de Vorbis et de LAME, à débit variable, et le débit
d'AAC, constant."""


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
		effects = made_effects(segment.effects)
		if effects is None:
			gain.link(after)
		else:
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


class EncodedFile:
	"""Adaptateur GStreamer d'AudioFile : le son reçu s'encode dans le format, au débit moyen demandé."""

	def __init__(self, path: Path, extension: str, rate: int) -> None:
		Gst.init(None)
		encoder = ENCODERS[extension].format(quality=QUALITIES[extension][rate])
		try:
			self.pipeline = cast(
				Gst.Pipeline,
				Gst.parse_launch(f"appsrc name=source format=time ! audioconvert ! {encoder} ! filesink name=file"),
			)
		except GLib.Error as error:
			raise ExportFailed(error.message) from error
		self.source = cast(Gst.Element, self.pipeline.get_by_name("source"))
		self.source.set_property("caps", Gst.Caps.from_string(RAW))
		self.source.set_property("max-bytes", PENDING)
		cast(Gst.Element, self.pipeline.get_by_name("file")).set_property("location", str(path))
		self.frames = 0
		self.pipeline.set_state(Gst.State.PLAYING)

	def write(self, sound: Sound) -> None:
		buffer = Gst.Buffer.new_wrapped(sound.astype("<f4").tobytes())
		buffer.pts = self.frames * Gst.SECOND // RATE
		buffer.duration = len(sound) * Gst.SECOND // RATE
		self.frames += len(sound)
		self.source.emit("push-buffer", buffer)
		self._wait(Gst.MessageType.ERROR, 0)
		while self.source.get_property("current-level-bytes") >= PENDING:
			self._wait(Gst.MessageType.ERROR, PAUSE)

	def finish(self) -> None:
		self.source.emit("end-of-stream")
		if not self._wait(Gst.MessageType.ERROR | Gst.MessageType.EOS, FINISHING_DELAY):
			raise ExportFailed(_("the encoder does not finish the file"))

	def _wait(self, kinds: Gst.MessageType, delay: int) -> bool:
		"""Attend un de ces messages, ce délai au plus ; vrai s'il est venu. Une erreur arrête l'export."""
		message = self.pipeline.get_bus().timed_pop_filtered(delay, kinds)
		if message is None:
			return False
		if message.type == Gst.MessageType.ERROR:
			raise ExportFailed(str(message.parse_error()[0].message))
		return True

	def close(self) -> None:
		self.pipeline.set_state(Gst.State.NULL)
