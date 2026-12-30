"""Adaptateur GStreamer du port des extraits d'un sonore (https://github.com/dascritch/machincast/issues/1006).

Un pipeline à part (uridecodebin, appsink sans synchronisation) décode aussi vite qu'il le peut la partie demandée, bornée
par un déplacement, comme la diffusion borne la lecture d'un sonore rogné. Le fichier n'est que lu.
"""

from pathlib import Path

import gi
import numpy

gi.require_version("Gst", "1.0")
from gi.repository import Gst  # noqa: E402

from machincast.i18n import _  # noqa: E402
from machincast.interface.transition_rules import RATE, Sound  # noqa: E402
from machincast.interface.wave_port import DecodingFailure  # noqa: E402
from machincast.listening.states import Pilot  # noqa: E402

GUARD_DELAY = 10
"""Secondes sans rien recevoir après lesquelles le décodage est bloqué
(https://github.com/dascritch/machincast/issues/504)."""
DESCRIPTION = (
	"uridecodebin name=source ! audioconvert ! audioresample"
	f" ! audio/x-raw,format=F32LE,layout=interleaved,rate={RATE},channels=2 ! appsink name=sink sync=false"
)


class GStreamerExcerpts:
	"""Adaptateur GStreamer pour ExcerptPort."""

	def decode(self, path: Path, start: float, duration: float) -> Sound:
		Gst.init(None)
		pipeline = Gst.parse_launch(DESCRIPTION)
		assert isinstance(pipeline, Gst.Bin)
		source, sink = pipeline.get_by_name("source"), pipeline.get_by_name("sink")
		assert (source is not None) and (sink is not None), _("install gstreamer1.0-plugins-base and -good")
		source.set_property("uri", Gst.filename_to_uri(str(path)))
		pilot = Pilot(pipeline)
		try:
			_place(pipeline, pilot, start, start + duration)
			return _read(pipeline, sink, start, round(duration * RATE))
		finally:
			pilot.switch_off()


def _place(pipeline: Gst.Bin, pilot: Pilot, start: float, end: float) -> None:
	"""Précharge le fichier, et n'en garde que cette partie."""
	pilot.to(Gst.State.PAUSED)
	pilot.wait(GUARD_DELAY)
	result, _current, _pending = pipeline.get_state(GUARD_DELAY * Gst.SECOND)
	if result != Gst.StateChangeReturn.SUCCESS:
		raise _failure(pipeline)
	flags = Gst.SeekFlags.FLUSH | Gst.SeekFlags.ACCURATE
	bounds = (Gst.SeekType.SET, round(start * Gst.SECOND), Gst.SeekType.SET, round(end * Gst.SECOND))
	pipeline.seek(1.0, Gst.Format.TIME, flags, *bounds)
	pilot.to(Gst.State.PLAYING)


def _read(pipeline: Gst.Bin, sink: Gst.Element, start: float, frames: int) -> Sound:
	samples = numpy.zeros((frames, 2), dtype=numpy.float32)
	while (sample := sink.emit("try-pull-sample", GUARD_DELAY * Gst.SECOND)) is not None:
		buffer = sample.get_buffer()
		found = numpy.frombuffer(buffer.extract_dup(0, buffer.get_size()), dtype="<f4").reshape(-1, 2)
		# Chaque morceau dit son instant : le premier ne tombe pas toujours juste sur le début demandé.
		first = round((buffer.pts / Gst.SECOND - start) * RATE)
		low, high = max(0, first), min(frames, first + len(found))
		if low < high:
			samples[low:high] = found[low - first : high - first]
	if not sink.get_property("eos"):
		raise _failure(pipeline)
	return samples


def _failure(pipeline: Gst.Bin) -> DecodingFailure:
	bus = pipeline.get_bus()
	assert bus is not None
	message = bus.pop_filtered(Gst.MessageType.ERROR)
	if message is None:
		return DecodingFailure(_("no sound within {delay:g} s").format(delay=GUARD_DELAY))
	error, _detail = message.parse_error()
	return DecodingFailure(str(error.message))
