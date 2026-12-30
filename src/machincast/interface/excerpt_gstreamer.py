"""Adaptateur GStreamer du port des extraits d'un sonore (https://github.com/dascritch/machincast/issues/1006).

Un pipeline à part (uridecodebin, appsink sans synchronisation) décode aussi vite qu'il le peut la partie demandée, bornée
par un déplacement, comme la diffusion borne la lecture d'un sonore rogné. Le fichier n'est que lu.
"""

from pathlib import Path
from typing import cast

import gi
import numpy

gi.require_version("Gst", "1.0")
from gi.repository import Gst  # noqa: E402

from machincast.i18n import _  # noqa: E402
from machincast.interface.transition_rules import RATE, Excerpt  # noqa: E402
from machincast.interface.wave_port import DecodingFailure  # noqa: E402
from machincast.listening.states import Pilot  # noqa: E402

GUARD_DELAY = 10
"""Secondes sans rien recevoir après lesquelles le décodage est bloqué
(https://github.com/dascritch/machincast/issues/504)."""
DESCRIPTION = (
	'uridecodebin uri="{uri}" ! audioconvert ! audioresample'
	f" ! audio/x-raw,format=F32LE,layout=interleaved,rate={RATE},channels=2 ! appsink name=sink sync=false"
)


class GStreamerExcerpts:
	"""Adaptateur GStreamer pour ExcerptPort."""

	def decode(self, path: Path, start: float, duration: float) -> Excerpt:
		Gst.init(None)
		pipeline = cast(Gst.Bin, Gst.parse_launch(DESCRIPTION.format(uri=Gst.filename_to_uri(str(path)))))
		pilot = Pilot(pipeline)
		try:
			_place(pipeline, pilot, start, start + duration)
			return Excerpt(_read(pipeline, start).read(start, round(duration * RATE)), start)
		finally:
			pilot.switch_off()


def _place(pipeline: Gst.Bin, pilot: Pilot, start: float, end: float) -> None:
	"""Précharge le fichier, et n'en garde que cette partie."""
	pilot.to(Gst.State.PAUSED)
	pilot.wait(GUARD_DELAY)
	if pipeline.get_state(GUARD_DELAY * Gst.SECOND)[0] != Gst.StateChangeReturn.SUCCESS:
		raise _failure(pipeline)
	flags = Gst.SeekFlags.FLUSH | Gst.SeekFlags.ACCURATE
	bounds = (Gst.SeekType.SET, round(start * Gst.SECOND), Gst.SeekType.SET, round(end * Gst.SECOND))
	pipeline.seek(1.0, Gst.Format.TIME, flags, *bounds)
	pilot.to(Gst.State.PLAYING)


def _read(pipeline: Gst.Bin, start: float) -> Excerpt:
	"""Tout ce qui se décode ; le premier morceau dit son instant, qui ne tombe pas toujours juste sur celui demandé."""
	sink = cast(Gst.Element, pipeline.get_by_name("sink"))
	chunks, instants = [numpy.zeros(0, dtype="<f4")], []
	while (sample := sink.emit("try-pull-sample", GUARD_DELAY * Gst.SECOND)) is not None:
		buffer = sample.get_buffer()
		chunks.append(numpy.frombuffer(buffer.extract_dup(0, buffer.get_size()), dtype="<f4"))
		instants.append(buffer.pts / Gst.SECOND)
	if not sink.get_property("eos"):
		raise _failure(pipeline)
	return Excerpt(numpy.concatenate(chunks).reshape(-1, 2), min(instants, default=start))


def _failure(pipeline: Gst.Bin) -> DecodingFailure:
	message = cast(Gst.Bus, pipeline.get_bus()).pop_filtered(Gst.MessageType.ERROR)
	if message is None:
		return DecodingFailure(_("no sound within {delay:g} s").format(delay=GUARD_DELAY))
	return DecodingFailure(str(message.parse_error()[0].message))
