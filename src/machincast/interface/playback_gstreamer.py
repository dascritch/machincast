"""Adaptateur GStreamer du port de la lecture en pré-écoute (https://github.com/dascritch/machincast/issues/1015).

Un fichier ou un stream se lit par playbin3 (machincast.audio.PLAYER). L'antenne et une entrée audio se captent, puis se
jouent sur la sortie de pré-écoute (source ! audioconvert ! audioresample ! level ! sortie). Sous PipeWire, l'antenne passe
par un lien (machincast.interface.binding) : le pipeline ne fait alors que mesurer, pour le VU-mètre
(https://github.com/dascritch/machincast/issues/24). Un son calculé passe de même, depuis la mémoire (appsrc).
"""

import dataclasses
from pathlib import Path

import gi

gi.require_version("Gst", "1.0")
from gi.repository import Gst  # noqa: E402

from machincast import service  # noqa: E402
from machincast.antenna_port import input_source, monitor_source  # noqa: E402
from machincast.audio import PLAYER, PREVIEW, UnavailableAudioOutput, create_output  # noqa: E402
from machincast.configuration import Audio  # noqa: E402
from machincast.i18n import _  # noqa: E402
from machincast.interface import binding  # noqa: E402
from machincast.interface.playback_port import (  # noqa: E402
	Destination,
	End,
	Format,
	News,
	Playback,
	PlaybackFailure,
	Tags,
)
from machincast.interface.transition_rules import RATE, Sound  # noqa: E402
from machincast.listening import states  # noqa: E402
from machincast.listening.level_port import INTERVAL  # noqa: E402
from machincast.listening.level_reading import reading  # noqa: E402
from machincast.shared.feed_access import Authentication  # noqa: E402
from machincast.stream_access import authenticate, http_status  # noqa: E402
from machincast.unavailable import Unavailable  # noqa: E402

PREROLLED = (Gst.State.PAUSED, Gst.State.PLAYING)
"""Les états d'un pipeline qui a reçu du son."""
IN_MEMORY = f"audio/x-raw,format=F32LE,layout=interleaved,rate={RATE},channels=2"
CHUNK = RATE // 10
"""Échantillons de chaque morceau d'un son calculé : un dixième de seconde."""


class GStreamerPlayback:
	"""Une lecture par un pipeline, dont l'élément « level » mesure le son."""

	def __init__(self, pipeline: Gst.Element, level: Gst.Element) -> None:
		self.pipeline = pipeline
		self._level = level
		self._piloted = states.Pilot(pipeline)
		self._format: Format | None = None

	def play(self) -> None:
		self._piloted.to(Gst.State.PLAYING)

	def pause(self) -> None:
		self._piloted.to(Gst.State.PAUSED)

	def close(self) -> None:
		self._piloted.switch_off()

	def seek(self, position: float) -> bool:
		# Un déplacement demandé pendant un changement d'état (une pause qui s'installe) serait perdu : il attend sa
		# fin, une demi-seconde au plus, après que son pilote l'a demandé, une demi-seconde au plus.
		self._piloted.wait(0.5)
		_result, current, _pending = self.pipeline.get_state(Gst.SECOND // 2)
		if current not in PREROLLED:
			return False
		flags = Gst.SeekFlags.FLUSH | Gst.SeekFlags.ACCURATE
		self.pipeline.seek_simple(Gst.Format.TIME, flags, round(position * Gst.SECOND))
		return True

	def set_volume(self, volume: float) -> None:
		self.pipeline.set_property("volume", volume)

	def started(self) -> bool:
		_result, current, _pending = self.pipeline.get_state(0)
		return current in PREROLLED

	def position(self) -> float | None:
		found, position = self.pipeline.query_position(Gst.Format.TIME)
		if not found:
			return None
		return float(position / Gst.SECOND)

	def duration(self) -> float | None:
		found, duration = self.pipeline.query_duration(Gst.Format.TIME)
		if (not found) or (duration <= 0):
			return None
		return float(duration / Gst.SECOND)

	def filling(self) -> float | None:
		query = Gst.Query.new_buffering(Gst.Format.TIME)
		if not self.pipeline.query(query):
			return None
		_busy, percentage = query.parse_buffering_percent()
		return float(percentage / 100)

	def read(self) -> News | None:
		"""Le prochain message du bus qui dit quelque chose de la lecture, les autres laissés ; puis le format du son, une
		fois, dès qu'il est connu."""
		bus = self.pipeline.get_bus()
		assert bus is not None
		while (message := bus.pop()) is not None:
			news = self._news(message)
			if news is not None:
				return news
		if self._format is None:
			self._format = self._read_format()
			return self._format
		return None

	def _news(self, message: Gst.Message) -> News | None:
		if message.type == Gst.MessageType.EOS:
			return End()
		if message.type == Gst.MessageType.ERROR:
			error, detail = message.parse_error()
			raise PlaybackFailure(str(error.message), http_status(detail))
		if message.type == Gst.MessageType.TAG:
			return _tags(message.parse_tag())
		if message.src == self._level:
			return reading(message.get_structure())
		return None

	def _read_format(self) -> Format | None:
		entry = self._level.get_static_pad("sink")
		assert entry is not None
		caps = entry.get_current_caps()
		if (caps is None) or (caps.get_size() == 0):
			return None
		structure = caps.get_structure(0)
		known_frequency, frequency = structure.get_int("rate")
		known_channels, channels = structure.get_int("channels")
		if (not known_frequency) or (not known_channels):
			return None
		return Format(frequency, channels)


def _tags(tags: Gst.TagList) -> Tags:
	codec = None
	found, text = tags.get_string(Gst.TAG_AUDIO_CODEC)
	if found:
		codec = text
	for name in (Gst.TAG_BITRATE, Gst.TAG_NOMINAL_BITRATE):
		found, bitrate = tags.get_uint(name)
		if (found) and (bitrate > 0):
			return Tags(codec, int(bitrate))
	return Tags(codec, None)


class RelayedPlayback(GStreamerPlayback):
	"""L'antenne ou une entrée audio, captée, ou un son calculé, joués à plein volume."""

	def set_volume(self, volume: float) -> None:
		"""Son pipeline n'a pas de volume."""


class LinkedPlayback(RelayedPlayback):
	"""L'antenne copiée sur la pré-écoute par des liens de PipeWire, tant qu'elle joue ; le pipeline ne fait que mesurer."""

	def __init__(self, pipeline: Gst.Element, level: Gst.Element, on_air: str, preview: str) -> None:
		super().__init__(pipeline, level)
		self._ends = (on_air, preview)
		self._links: list[binding.Pair] = []

	def play(self) -> None:
		super().play()
		if self._links:
			return
		try:
			self._links = binding.pairs(*self._ends)
			binding.link(self._links)
		except binding.ImpossibleBinding as error:
			raise Unavailable(str(error)) from None

	def pause(self) -> None:
		super().pause()
		self._unbind()

	def close(self) -> None:
		self._unbind()
		super().close()

	def _unbind(self) -> None:
		binding.unbind(self._links)
		self._links = []


def _made(factory: str) -> Gst.Element:
	item = Gst.ElementFactory.make(factory, None)
	assert item is not None, _("install gstreamer1.0-plugins-base and -good")
	return item


def _meter() -> Gst.Element:
	level = _made("level")
	level.set_property("interval", round(INTERVAL * Gst.SECOND))
	level.set_property("post-messages", True)
	return level


def _output(destination: Destination) -> Gst.Element:
	"""La sortie de pré-écoute ; lève Unavailable si son greffon manque."""
	try:
		return create_output(destination.output, destination.device, presentation=PREVIEW)
	except UnavailableAudioOutput as error:
		raise Unavailable(str(error)) from None


def _relayed(name: str, source: Gst.Element, output: Gst.Element) -> tuple[Gst.Pipeline, Gst.Element]:
	"""Le pipeline qui joue la source captée sur la sortie, et son élément level."""
	pipeline = Gst.Pipeline.new(name)
	level = _meter()
	items = [source, _made("audioconvert"), _made("audioresample"), level, output]
	for item in items:
		pipeline.add(item)
	for before, after in zip(items, items[1:], strict=False):
		before.link(after)
	return pipeline, level


def _in_memory(sound: Sound) -> Gst.Element:
	"""La source d'un son calculé, donné par morceaux : ses niveaux se mesurent alors au fil de la lecture."""
	source = _made("appsrc")
	source.set_property("format", Gst.Format.TIME)
	source.set_property("caps", Gst.Caps.from_string(IN_MEMORY))
	for first in range(0, len(sound), CHUNK):
		chunk = sound[first : first + CHUNK]
		buffer = Gst.Buffer.new_wrapped(chunk.astype("<f4").tobytes())
		buffer.pts = round(first / RATE * Gst.SECOND)
		buffer.duration = round(len(chunk) / RATE * Gst.SECOND)
		source.emit("push-buffer", buffer)
	source.emit("end-of-stream")
	return source


def _on_air_to_link(audio: Audio) -> str | None:
	"""Le périphérique de l'antenne, quand elle s'écoute par un lien de PipeWire : sur la sortie pipewire, qui est aussi
	celle de la pré-écoute. Pas avec le service de diffusion, dont le PipeWire n'est pas celui de la session : le pipeline
	relaie alors le son de l'un à l'autre (https://github.com/dascritch/machincast/issues/381)."""
	output, device = audio.monitored_on_air()
	if (output != "pipewire") or (service.pipewire_socket() is not None):
		return None
	return device


def _authenticate(_player: Gst.Element, element: Gst.Element, authentication: Authentication | None) -> None:
	authenticate(element, authentication)


def _player(address: str, destination: Destination) -> tuple[Gst.Element, Gst.Element]:
	"""playbin3 sur cette adresse, et son élément level."""
	player, level = _made(PLAYER), _meter()
	output = _output(destination)
	if destination.output == "dummy":
		# La sortie factice joue au rythme du temps réel, comme un vrai périphérique.
		output.set_property("sync", True)
	player.set_property("audio-filter", level)
	player.set_property("audio-sink", output)
	player.set_property("uri", address)
	return player, level


class GStreamerPlaybacks:
	"""Adaptateur GStreamer pour PlaybackPort."""

	def file(self, path: Path, destination: Destination) -> Playback:
		return GStreamerPlayback(*_player(str(Gst.filename_to_uri(str(path))), destination))

	def stream(
		self, address: str, destination: Destination, *, buffer: float, authentication: Authentication | None
	) -> Playback:
		player, level = _player(address, destination)
		player.set_property("buffer-duration", round(buffer * Gst.SECOND))
		# L'authentification du feed, donnée à la source HTTP (https://github.com/dascritch/machincast/issues/804).
		player.connect("source-setup", _authenticate, authentication)
		return GStreamerPlayback(player, level)

	def sound(self, sound: Sound, destination: Destination) -> Playback:
		output = _output(destination)
		output.set_property("sync", True)
		return RelayedPlayback(*_relayed("enchainement", _in_memory(sound), output))

	def on_air(self, audio: Audio, destination: Destination) -> Playback:
		source = monitor_source(audio)
		device = _on_air_to_link(audio)
		if device is None:
			return RelayedPlayback(*_relayed("ecoute-antenne", source, _output(destination)))
		silent = _made("fakesink")
		silent.set_property("sync", False)
		return LinkedPlayback(*_relayed("ecoute-antenne", source, silent), device, destination.device)

	def input(self, audio: Audio, device: str, destination: Destination) -> Playback:
		source = input_source(dataclasses.replace(audio, output=destination.output), device)
		return RelayedPlayback(*_relayed("pre-ecoute-entree", source, _output(destination)))
