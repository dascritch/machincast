"""L'encodage du son de l'antenne pour une destination (https://github.com/dascritch/machincast/issues/386).

Le pipeline capte le port de monitoring de la carte de l'antenne (machincast.antenna_port, comme le VU-mètre de Machin
interface), le convertit en stéréo à RATE Hz, refait ses horodatages (audiorate), puis l'encode dans le format de la
destination, jusqu'à un appsink. Sans audiorate, l'encodeur MP3 de GStreamer 1.28 jetait 40 % du son capté par
PipeWire : le flux était haché, et sa musique sautait en avant (https://github.com/dascritch/machincast/issues/811). Ce
qu'il donne est gardé par l'appsink, sans Python dans le fil du son (Collected), et le fil de la destination le prend
(pull) : un relais lent ou injoignable ne bloque jamais la capture. Au-delà de KEPT morceaux en attente, les plus
anciens partent.

- MP3 : lamemp3enc, en débit constant ;
- AAC : voaacenc, en débit constant, en trames ADTS ;
- Ogg Vorbis : vorbisenc, en débit constant (géré, minimum et maximum au débit) ou variable borné (géré, maximum au
  débit), puis oggmux. Le titre est un commentaire Vorbis, TITLE : un nouveau titre, ou une nouvelle connexion au
  relais, qui attend les en-têtes, commence un nouveau flux chaîné (rechain). La chaîne d'encodage précédente reçoit
  la fin de son flux (EOS) ; ses dernières pages partent avant les premières de la nouvelle.
"""

import threading

import gi

gi.require_version("Gst", "1.0")
from gi.repository import GLib, Gst  # noqa: E402

from machincast import antenna_port  # noqa: E402
from machincast.audio import STREAMING  # noqa: E402
from machincast.configuration import Audio  # noqa: E402
from machincast_streaming.destinations import AAC, CBR, MP3, OGG, Destination  # noqa: E402
from machincast_streaming.texts import t  # noqa: E402

RATE = 44100
KEPT = 500
"""Les morceaux encodés gardés, quand le fil de la destination ne les prend pas."""
SWITCH_DELAY = 2.0
"""Secondes laissées à la capture pour atteindre la chaîne d'encodage à remplacer."""


class EncodingFailed(Exception):
	"""Le pipeline ne s'est pas construit, ou il est en erreur : le message dit pourquoi."""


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
"""Les éléments GStreamer de chaque format, que la fiche d'une destination vérifie avant de le proposer
(https://github.com/dascritch/machincast/issues/797)."""


def available(format_: str) -> bool:
	"""Les éléments GStreamer du format sont installés sur le poste."""
	Gst.init(None)
	for element in ELEMENTS.get(format_, ()):
		if Gst.ElementFactory.find(element) is None:
			return False
	return format_ in ELEMENTS


class Collected:
	"""Ce qu'une chaîne d'encodage a donné, gardé par son appsink, et si son flux est fini.

	Aucun Python ne tourne dans les fils de GStreamer (https://github.com/dascritch/machincast/issues/386) : l'appsink
	garde les morceaux encodés, au plus KEPT, et le fil de la destination vient les prendre (take). Recueillis par un
	signal, chaque morceau attendait le verrou global de Python, que Machin player tient souvent : la capture en
	direct prenait du retard, et le flux sautait des morceaux de son, haché. La fin d'un flux chaîné n'attend pas que
	ses morceaux soient pris (wait-on-eos) : c'est le fil qui l'envoie qui les prend."""

	def __init__(self, chain: Gst.Bin) -> None:
		self.chain = chain
		sink = chain.get_by_name("out")
		assert sink is not None
		self.sink = sink

	def _pull(self, timeout: float) -> bytes | None:
		sample = self.sink.emit("try-pull-sample", int(timeout * Gst.SECOND))
		if sample is None:
			return None
		buffer = sample.get_buffer()
		return bytes(buffer.extract_dup(0, buffer.get_size()))

	def take(self, timeout: float) -> bytes:
		"""Ce qui attend ; vide si rien n'arrive dans le délai, ou si le flux est fini."""
		first = self._pull(timeout)
		if first is None:
			return b""
		pieces = [first]
		following = self._pull(0)
		while following is not None:
			pieces.append(following)
			following = self._pull(0)
		return b"".join(pieces)

	def finished(self) -> bool:
		"""Le flux est fini, et tout ce qu'il a donné a été pris."""
		return bool(self.sink.get_property("eos"))


class Encoding:
	"""Le son de l'antenne, encodé pour une destination."""

	def __init__(self, destination: Destination, audio: Audio) -> None:
		Gst.init(None)
		self.destination = destination
		self.chained = destination.format not in (MP3, AAC)
		"""Ogg : le titre est dans le flux, et chaque titre commence un flux chaîné."""
		self.lock = threading.Lock()
		self.draining: Collected | None = None
		"""La chaîne d'encodage remplacée, qui finit de donner ses dernières pages."""
		try:
			source = antenna_port.monitor_source(audio, STREAMING)
		except antenna_port.Unavailable as error:
			raise EncodingFailed(str(error)) from None
		try:
			conversion = Gst.parse_bin_from_description(
				f"audioconvert ! audioresample ! audiorate ! audio/x-raw,rate={RATE},channels=2 ! queue name=feed", True
			)
		except GLib.Error as error:
			raise EncodingFailed(error.message) from None
		self.pipeline = Gst.Pipeline.new(None)
		self.pipeline.add(source)
		self.pipeline.add(conversion)
		source.link(conversion)
		self.feed = conversion
		self.current = Collected(self._chain(""))
		self.pipeline.add(self.current.chain)
		conversion.link(self.current.chain)
		if self.pipeline.set_state(Gst.State.PLAYING) == Gst.StateChangeReturn.FAILURE:
			self.stop()
			raise EncodingFailed(t("the encoding pipeline does not start"))

	def _chain(self, title: str) -> Gst.Bin:
		"""L'encodeur, son multiplexeur et l'appsink ; en Ogg, le titre en commentaire Vorbis."""
		description = (
			f"{encoder(self.destination)} ! appsink name=out sync=false max-buffers={KEPT} drop=true wait-on-eos=false"
		)
		try:
			chain = Gst.parse_bin_from_description(description, True)
		except GLib.Error as error:
			raise EncodingFailed(error.message) from None
		vorbis = chain.get_by_name("vorbis")
		if (vorbis is not None) and (title != ""):
			tags = Gst.TagList.new_empty()
			tags.add_value(Gst.TagMergeMode.REPLACE, Gst.TAG_TITLE, title)
			vorbis.merge_tags(tags, Gst.TagMergeMode.REPLACE)  # type: ignore[attr-defined]  # GstTagSetter
		return chain

	def failure(self) -> str | None:
		"""L'erreur du pipeline, s'il en a une."""
		message = self.pipeline.get_bus().pop_filtered(Gst.MessageType.ERROR)
		if message is None:
			return None
		error, _debug = message.parse_error()
		return str(error.message)

	def pull(self, timeout: float) -> bytes:
		"""Ce que l'encodage a donné : d'abord la fin de la chaîne remplacée, puis la chaîne en cours ; vide, s'il n'a
		rien donné dans le délai."""
		with self.lock:
			draining = self.draining
			current = self.current
		if draining is None:
			return current.take(timeout)
		data = draining.take(timeout)
		if draining.finished():
			self._drop(draining)
		return data

	def _drop(self, collected: Collected) -> None:
		with self.lock:
			if self.draining is collected:
				self.draining = None
		collected.chain.set_state(Gst.State.NULL)
		self.pipeline.remove(collected.chain)

	def rechain(self, title: str) -> None:
		"""En Ogg, un nouveau flux chaîné, au titre donné : la chaîne en cours finit son flux, puis la nouvelle prend
		la suite, dès que la capture l'atteint. Une chaîne qui finissait encore le sien est laissée."""
		if not self.chained:
			return
		with self.lock:
			previous = self.draining
		if previous is not None:
			self._drop(previous)
		new = Collected(self._chain(title))
		output = self.feed.get_static_pad("src")
		queue = self.feed.get_by_name("feed")
		assert (output is not None) and (queue is not None)
		# La sonde se pose sur la file elle-même : le son ne passe pas par les sondes d'une ghost pad.
		blocked = queue.get_static_pad("src")
		new_entry = new.chain.get_static_pad("sink")
		assert (blocked is not None) and (new_entry is not None)
		# La nouvelle chaîne démarre avant la sonde : changer d'état dans le fil du son le bloquerait.
		self.pipeline.add(new.chain)
		new.chain.sync_state_with_parent()
		done = threading.Event()

		def switch(_pad: Gst.Pad, _info: Gst.PadProbeInfo) -> Gst.PadProbeReturn:
			with self.lock:
				entry = self.current.chain.get_static_pad("sink")
				assert entry is not None
				output.unlink(entry)
				output.link(new_entry)
				self.draining = self.current
				self.current = new
			done.set()
			return Gst.PadProbeReturn.REMOVE

		probe = blocked.add_probe(Gst.PadProbeType.BLOCK_DOWNSTREAM, switch)
		if not done.wait(SWITCH_DELAY):
			blocked.remove_probe(probe)
			new.chain.set_state(Gst.State.NULL)
			self.pipeline.remove(new.chain)
			raise EncodingFailed(t("the capture of the on-air sound has given nothing"))
		# La fin du flux de la chaîne remplacée, hors du fil du son : ses dernières pages partent avant la suite.
		with self.lock:
			old = self.draining
		if old is not None:
			old_entry = old.chain.get_static_pad("sink")
			assert old_entry is not None
			old_entry.send_event(Gst.Event.new_eos())

	def stop(self) -> None:
		self.pipeline.set_state(Gst.State.NULL)
