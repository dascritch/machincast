"""L'écriture d'un nouveau fichier sonore, encodé par GStreamer : l'export d'une simulation
(https://github.com/dascritch/machincast/issues/107), l'enregistrement d'une source en direct
(https://github.com/dascritch/machincast/issues/733). Aucune sortie audio n'est ouverte.

Le fichier s'écrit sous un nom provisoire ; machincast.protection.create_sound lui donne le sien.
"""

from pathlib import Path
from typing import cast

import gi
import numpy
from numpy.typing import NDArray

gi.require_version("Gst", "1.0")
from gi.repository import GLib, Gst  # noqa: E402

from machincast.i18n import _  # noqa: E402

FRAME_SIZE = 8
"""Octets d'un échantillon stéréo."""
PENDING = 5
"""Secondes de son que l'encodeur garde en attente : au-delà, write l'attend."""
PAUSE = Gst.SECOND // 50
FINISHING_DELAY = 60 * Gst.SECOND
"""Ce que l'encodeur a pour finir son fichier, quand il a reçu tout le son."""


class EncodingFailed(Exception):
	"""Un fichier sonore ne peut pas s'écrire : le message dit pourquoi."""


def raw(sampling: int) -> str:
	"""Le son stéréo que SoundWriter reçoit, à ce nombre d'échantillons par seconde."""
	return f"audio/x-raw,format=F32LE,layout=interleaved,rate={sampling},channels=2"


class SoundWriter:
	"""Le son reçu s'encode dans ce fichier. encoder : une description de GStreamer (shared.sound_formats.encoder)."""

	def __init__(self, path: Path, encoder: str, sampling: int) -> None:
		Gst.init(None)
		try:
			self.pipeline = cast(
				Gst.Pipeline,
				Gst.parse_launch(f"appsrc name=source format=time ! audioconvert ! {encoder} ! filesink name=file"),
			)
		except GLib.Error as error:
			raise EncodingFailed(error.message) from error
		self.sampling = sampling
		self.source = cast(Gst.Element, self.pipeline.get_by_name("source"))
		self.source.set_property("caps", Gst.Caps.from_string(raw(sampling)))
		self.source.set_property("max-bytes", PENDING * sampling * FRAME_SIZE)
		cast(Gst.Element, self.pipeline.get_by_name("file")).set_property("location", str(path))
		self.frames = 0
		self.error: str | None = None
		"""Ce qui a arrêté l'encodage."""
		self.pipeline.set_state(Gst.State.PLAYING)

	def write(self, sound: NDArray[numpy.float32]) -> None:
		"""Un son stéréo, une ligne par échantillon ; lève EncodingFailed."""
		buffer = Gst.Buffer.new_wrapped(sound.astype("<f4").tobytes())
		buffer.pts = self.frames * Gst.SECOND // self.sampling
		buffer.duration = len(sound) * Gst.SECOND // self.sampling
		self.frames += len(sound)
		self.source.emit("push-buffer", buffer)
		self._wait(Gst.MessageType.ERROR, 0)
		while self.source.get_property("current-level-bytes") >= self.source.get_property("max-bytes"):
			self._wait(Gst.MessageType.ERROR, PAUSE)

	def finish(self) -> None:
		"""Attend que tout soit écrit ; lève EncodingFailed, aussitôt si l'encodage s'est déjà arrêté."""
		if self.error is not None:
			raise EncodingFailed(self.error)
		self.source.emit("end-of-stream")
		if not self._wait(Gst.MessageType.ERROR | Gst.MessageType.EOS, FINISHING_DELAY):
			raise EncodingFailed(_("the encoder does not finish the file"))

	def _wait(self, kinds: Gst.MessageType, delay: int) -> bool:
		"""Attend un de ces messages, ce délai au plus ; vrai s'il est venu. Une erreur lève EncodingFailed."""
		message = self.pipeline.get_bus().timed_pop_filtered(delay, kinds)
		if message is None:
			return False
		if message.type == Gst.MessageType.ERROR:
			self.error = str(message.parse_error()[0].message)
			raise EncodingFailed(self.error)
		return True

	def close(self) -> None:
		self.pipeline.set_state(Gst.State.NULL)

	def end(self) -> None:
		"""Finit le fichier, puis le ferme, même s'il ne se finit pas ; lève EncodingFailed."""
		try:
			self.finish()
		finally:
			self.close()
