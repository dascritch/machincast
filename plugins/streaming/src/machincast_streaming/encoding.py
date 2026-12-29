"""L'encodage du son de l'antenne pour une destination (https://github.com/dascritch/machincast/issues/386).

Deux pipelines (https://github.com/dascritch/machincast/issues/811) :

- la capture, en direct, prend le port de monitoring de la carte de l'antenne (machincast.antenna_port, comme le
  VU-mètre de Machin interface), et le convertit en son brut, stéréo, S16LE à RATE Hz, jusqu'à un proxysink ;
- l'encodage, qui n'est pas en direct, le reçoit par un proxysrc, puis une file qui jette le plus ancien au-delà de
  KEPT secondes, et l'encode dans le format de la destination ; le flux encodé sort par un tube (fdsink).

Sous GStreamer 1.28 et PipeWire 1.6, un élément qui accumule les tampons dans le pipeline en direct, l'encodeur ou un
découpage en morceaux, faisait perdre jusqu'à 50 % du son à la capture elle-même : le flux était haché, et sa
musique sautait en avant. Relié par proxysink et proxysrc, l'encodage reçoit tout.

Aucun Python ne touche au son : le fil de la destination lit d'un seul appel tout ce que le tube contient (pull).
Recueilli morceau par morceau, chaque morceau attendait le verrou global de Python, qu'un autre fil tient souvent.
Un relais lent ou injoignable ne bloque jamais la capture : la file de l'encodage jette le son le plus ancien.

- MP3 : lamemp3enc, en débit constant ;
- AAC : voaacenc, en débit constant, en trames ADTS ;
- Ogg Vorbis : vorbisenc, en débit constant (géré, minimum et maximum au débit) ou variable borné (géré, maximum au
  débit), puis oggmux. Le titre est un commentaire Vorbis, TITLE : un nouveau titre, ou une nouvelle connexion au
  relais, qui attend les en-têtes, commence un nouveau flux chaîné (rechain). La chaîne d'encodage précédente reçoit
  la fin de son flux (EOS) ; ses dernières pages partent avant les premières de la nouvelle.
"""

import contextlib
import fcntl
import os
import select
import threading

import gi

gi.require_version("Gst", "1.0")
from gi.repository import GLib, Gst  # noqa: E402

from machincast import antenna_port  # noqa: E402
from machincast.audio import STREAMING  # noqa: E402
from machincast.configuration import Audio  # noqa: E402
from machincast.unavailable import Unavailable  # noqa: E402
from machincast_streaming.destinations import AAC, CBR, MP3, OGG, Destination  # noqa: E402
from machincast_streaming.texts import t  # noqa: E402

RATE = 44100
RAW = f"audio/x-raw,format=S16LE,rate={RATE},channels=2,layout=interleaved"
"""Le son brut que la capture donne à l'encodage."""
KEPT = 10
"""Secondes de son brut que la file de l'encodage garde, quand le fil de la destination ne lit plus le tube."""
PIPE_SIZE = 1 << 18
"""Ce que le tube de sortie garde, en octets : seize secondes de flux à 128 kb/s."""
SWITCH_DELAY = 2.0
"""Secondes laissées au son pour atteindre la chaîne d'encodage à remplacer, puis à celle-ci pour finir son flux."""


class EncodingFailed(Exception):
	"""Un pipeline ne s'est pas construit, ou il est en erreur : le message dit pourquoi."""


def encoder(destination: Destination) -> str:
	"""La description GStreamer de l'encodeur, et de son multiplexeur, de la destination."""
	rate = destination.bitrate * 1000
	if destination.format == MP3:
		return f"lamemp3enc target=bitrate cbr=true bitrate={destination.bitrate}"
	if destination.format == AAC:
		return f"voaacenc bitrate={rate} ! audio/mpeg,stream-format=adts"
	if destination.mode == CBR:
		return f"vorbisenc name=vorbis managed=true bitrate={rate} min-bitrate={rate} max-bitrate={rate} ! oggmux"
	return f"vorbisenc name=vorbis managed=true max-bitrate={rate} ! oggmux"


ELEMENTS = {MP3: ("lamemp3enc",), AAC: ("voaacenc",), OGG: ("vorbisenc", "oggmux")}
BRIDGE = ("proxysink", "proxysrc")
"""Les éléments qui relient la capture à l'encodage, pour tous les formats (https://github.com/dascritch/machincast/issues/811)."""
"""Les éléments GStreamer de chaque format, que la fiche d'une destination vérifie avant de le proposer
(https://github.com/dascritch/machincast/issues/797)."""


def available(format_: str) -> bool:
	"""Les éléments GStreamer du format sont installés sur le poste."""
	Gst.init(None)
	for element in (*ELEMENTS.get(format_, ()), *BRIDGE):
		if Gst.ElementFactory.find(element) is None:
			return False
	return format_ in ELEMENTS


def _failure(pipeline: Gst.Pipeline) -> str | None:
	bus = pipeline.get_bus()
	if bus is None:
		return None
	message = bus.pop_filtered(Gst.MessageType.ERROR)
	if message is None:
		return None
	error, _debug = message.parse_error()
	return str(error.message)


class Piped:
	"""Le tube où une chaîne d'encodage écrit son flux (fdsink)."""

	def __init__(self) -> None:
		self.reading, self.writing = os.pipe()
		os.set_blocking(self.reading, False)
		with contextlib.suppress(OSError):
			fcntl.fcntl(self.writing, fcntl.F_SETPIPE_SZ, PIPE_SIZE)

	def wait(self, timeout: float) -> None:
		"""Attend que le tube ait quelque chose, au plus le délai."""
		if self.reading >= 0:
			select.select([self.reading], [], [], timeout)

	def take(self) -> bytes:
		"""Tout ce qui attend dans le tube ; vide s'il n'y a rien."""
		pieces = []
		while self.reading >= 0:
			try:
				piece = os.read(self.reading, PIPE_SIZE)
			except BlockingIOError:
				break
			if piece == b"":
				break
			pieces.append(piece)
		return b"".join(pieces)

	def close(self) -> None:
		for descriptor in (self.writing, self.reading):
			if descriptor >= 0:
				os.close(descriptor)
		self.writing, self.reading = -1, -1


class Chain:
	"""L'encodeur, son multiplexeur et le tube de sortie ; en Ogg, le titre en commentaire Vorbis."""

	def __init__(self, destination: Destination, title: str) -> None:
		self.output = Piped()
		description = f"audioconvert ! {encoder(destination)} ! fdsink name=out sync=false"
		try:
			chain = Gst.parse_bin_from_description(description, True)
		except GLib.Error as error:
			self.output.close()
			raise EncodingFailed(error.message) from None
		self.bin = chain
		out = chain.get_by_name("out")
		assert out is not None
		out.set_property("fd", self.output.writing)
		self.ended = threading.Event()
		"""La fin du flux a traversé la chaîne : ses dernières pages sont dans le tube."""
		entry = out.get_static_pad("sink")
		assert entry is not None
		entry.add_probe(Gst.PadProbeType.EVENT_DOWNSTREAM, self._watch)
		vorbis = chain.get_by_name("vorbis")
		if (vorbis is not None) and (title != ""):
			tags = Gst.TagList.new_empty()
			tags.add_value(Gst.TagMergeMode.REPLACE, Gst.TAG_TITLE, title)
			vorbis.merge_tags(tags, Gst.TagMergeMode.REPLACE)  # type: ignore[attr-defined]  # GstTagSetter

	def _watch(self, _pad: Gst.Pad, info: Gst.PadProbeInfo) -> Gst.PadProbeReturn:
		"""Une fois par flux, à sa fin : jamais pour le son lui-même."""
		event = info.get_event()
		if (event is not None) and (event.type == Gst.EventType.EOS):
			self.ended.set()
		return Gst.PadProbeReturn.OK


class Encoding:
	"""Le son de l'antenne, capté en direct, puis encodé à part pour une destination."""

	def __init__(self, destination: Destination, audio: Audio | None) -> None:
		"""Sans audio, un blanc : le test de diffusion (https://github.com/dascritch/machincast/issues/822), ou l'absence de
		Machin player (https://github.com/dascritch/machincast/issues/1254)."""
		Gst.init(None)
		self.destination = destination
		self.audio = audio
		self.chained = destination.format not in (MP3, AAC)
		"""Ogg : le titre est dans le flux, et chaque titre commence un flux chaîné."""
		self.leftover = b""
		"""Les dernières pages d'une chaîne remplacée, qui partent avant celles de la suivante."""
		source: Gst.Element
		try:
			if audio is None:
				source = Gst.parse_bin_from_description("audiotestsrc is-live=true wave=silence", True)
			else:
				source = antenna_port.monitor_source(audio, STREAMING)
		except Unavailable as error:
			raise EncodingFailed(str(error)) from None
		except GLib.Error as error:
			raise EncodingFailed(error.message) from None
		try:
			conversion = Gst.parse_bin_from_description(
				f"audioconvert ! audioresample ! {RAW} ! proxysink name=bridge", True
			)
			entry = Gst.parse_bin_from_description(
				"proxysrc name=entry ! queue name=feed leaky=downstream max-size-buffers=0 max-size-bytes=0"
				f" max-size-time={KEPT * Gst.SECOND}",
				True,
			)
		except GLib.Error as error:
			raise EncodingFailed(error.message) from None
		self.pipeline = Gst.Pipeline.new(None)
		"""La capture, en direct."""
		self.pipeline.add(source)
		self.pipeline.add(conversion)
		source.link(conversion)
		self.encoding = Gst.Pipeline.new(None)
		"""L'encodage, qui n'est pas en direct."""
		self.encoding.add(entry)
		bridge = conversion.get_by_name("bridge")
		proxy = entry.get_by_name("entry")
		assert (bridge is not None) and (proxy is not None)
		proxy.set_property("proxysink", bridge)
		self.feed = entry
		self.chain = Chain(destination, "")
		self.encoding.add(self.chain.bin)
		entry.link(self.chain.bin)
		clock = Gst.SystemClock.obtain()
		self.pipeline.use_clock(clock)
		self.encoding.use_clock(clock)
		if self.encoding.set_state(Gst.State.PLAYING) == Gst.StateChangeReturn.FAILURE:
			self.stop()
			raise EncodingFailed(t("the encoding pipeline does not start"))
		if self.pipeline.set_state(Gst.State.PLAYING) == Gst.StateChangeReturn.FAILURE:
			self.stop()
			raise EncodingFailed(t("the encoding pipeline does not start"))

	def failure(self) -> str | None:
		"""L'erreur de la capture ou de l'encodage, s'il y en a une."""
		return (_failure(self.pipeline)) or (_failure(self.encoding))

	def pull(self, timeout: float) -> bytes:
		"""Ce que l'encodage a donné : d'abord la fin de la chaîne remplacée ; vide, si rien n'est arrivé dans le
		délai."""
		if self.leftover == b"":
			self.chain.output.wait(timeout)
		data = self.leftover + self.chain.output.take()
		self.leftover = b""
		return data

	def rechain(self, title: str) -> None:
		"""En Ogg, un nouveau flux chaîné, au titre donné : la chaîne en cours finit son flux, et ses dernières pages
		partent avant celles de la nouvelle, qui prend la suite dès que le son l'atteint."""
		if not self.chained:
			return
		previous = self.chain
		new = Chain(self.destination, title)
		output = self.feed.get_static_pad("src")
		queue = self.feed.get_by_name("feed")
		assert (output is not None) and (queue is not None)
		# La sonde se pose sur la file elle-même : le son ne passe pas par les sondes d'une ghost pad.
		blocked = queue.get_static_pad("src")
		new_entry = new.bin.get_static_pad("sink")
		old_entry = previous.bin.get_static_pad("sink")
		assert (blocked is not None) and (new_entry is not None) and (old_entry is not None)
		# La nouvelle chaîne démarre avant la sonde : changer d'état dans le fil du son le bloquerait.
		self.encoding.add(new.bin)
		new.bin.sync_state_with_parent()
		done = threading.Event()

		def switch(_pad: Gst.Pad, _info: Gst.PadProbeInfo) -> Gst.PadProbeReturn:
			output.unlink(old_entry)
			output.link(new_entry)
			done.set()
			return Gst.PadProbeReturn.REMOVE

		probe = blocked.add_probe(Gst.PadProbeType.BLOCK_DOWNSTREAM, switch)
		if not done.wait(SWITCH_DELAY):
			blocked.remove_probe(probe)
			new.bin.set_state(Gst.State.NULL)
			self.encoding.remove(new.bin)
			new.output.close()
			raise EncodingFailed(t("the capture of the on-air sound has given nothing"))
		self.chain = new
		# La fin du flux de la chaîne remplacée, hors du fil du son : ses dernières pages partent avant la suite.
		pieces = [previous.output.take()]
		old_entry.send_event(Gst.Event.new_eos())
		previous.ended.wait(SWITCH_DELAY)
		previous.bin.set_state(Gst.State.NULL)
		self.encoding.remove(previous.bin)
		pieces.append(previous.output.take())
		previous.output.close()
		self.leftover += b"".join(pieces)

	def stop(self) -> None:
		self.pipeline.set_state(Gst.State.NULL)
		self.encoding.set_state(Gst.State.NULL)
		self.chain.bin.set_state(Gst.State.NULL)
		self.chain.output.close()
