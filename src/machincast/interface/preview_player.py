"""Le lecteur de la pré-écoute, sans fenêtre ni Qt (https://github.com/dascritch/machincast/issues/116,
https://github.com/dascritch/machincast/issues/1212).

Player ouvre une lecture par un port (machincast.interface.playback_port), et la relève quand on le lui demande : la
fenêtre de pré-écoute et l'onglet Enchaînements le font par un minuteur. La CI le joue ainsi avec GStreamer seul.

Lecteur bloqué (https://github.com/dascritch/machincast/issues/504) : avec GStreamer 1.28.2, playbin3 ne démarre
parfois jamais, sans erreur ni fin. decodebin3 ne crée pas de décodeur, et la sortie attend un son qui ne vient pas
(environ une lecture sur cent d'un FLAC d'une seconde, sous charge). Comme une voie de l'antenne
(https://github.com/dascritch/machincast/issues/281), un fichier dont la lecture n'a pas reçu de son
GUARD_DELAY après son ouverture est relancé dans une nouvelle lecture, dans l'état demandé, lecture ou pause,
RELAUNCHES fois au plus, puis signalé. Le journal note chaque relance. Un déplacement demandé avant que la lecture ait
reçu du son attend qu'elle en ait, au lieu d'être perdu. Un stream, qui a son propre délai de connexion, et l'écoute de
l'antenne n'y sont pas soumis.

Lecture muette (https://github.com/dascritch/machincast/issues/1279) : sur un périphérique absent, le serveur de son
accepte la lecture, qui reste au début sans rien faire entendre. Un fichier ou un son calculé dont la position n'avance
plus depuis MUTE_DELAY s'arrête, et l'erreur nomme le périphérique.
"""

import logging
import time
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from machincast.configuration import Audio, AudioOutput
from machincast.i18n import _, decimal
from machincast.interface.connection_error import Diagnosis
from machincast.interface.playback_port import (
	Destination,
	End,
	Format,
	News,
	Playback,
	PlaybackFailure,
	PlaybackPort,
	Tags,
)
from machincast.interface.transition_rules import Sound
from machincast.listening.level_reading import Reading
from machincast.shared.feed_access import Authentication
from machincast.unavailable import Unavailable

if TYPE_CHECKING:
	from machincast.interface.timeline import Plan

STREAM_BUFFER = 5
"""Secondes de son qu'un stream sans feed reçoit d'avance ; celui d'un feed, la mémoire tampon du feed
(https://github.com/dascritch/machincast/issues/803)."""
CONNECTION_FAILED = _("connection to {address} failed: {error}")
FALLBACK_PLAYED = _("Fallback address played: {address} ({failed}: {reason})")
SEARCHING = _("looking for the cause…")
GUARD_DELAY = 2.0
"""Secondes laissées à un fichier pour que sa lecture démarre (état PLAYING) : il y faut d'ordinaire moins de 0,1 s,
même sous charge ; au-delà, le lecteur est bloqué (https://github.com/dascritch/machincast/issues/504)."""
RELAUNCHES = 2
"""Relances d'un lecteur bloqué, avant de signaler la lecture impossible."""
BLOCKED = _("no sound {delay} s after its start, after {relaunches} relaunches")
MUTE_DELAY = 3.0
"""Secondes laissées à une lecture pour avancer : plus qu'à une lecture pour démarrer, relancée avant."""
MUTE = _(
	"no sound comes out on “{device}”: check that this device is connected, or choose another output in the pre-listen"
	" window"
)

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Source:
	"""Ce que la pré-écoute joue."""

	title: str
	address: str
	"""Chemin du fichier, ou adresse du stream."""
	stream: bool
	duration: float | None
	"""Durée en base, en secondes, montrée avant la lecture."""
	on_air: Audio | None = None
	"""L'antenne, écoutée sur son port de monitoring (https://github.com/dascritch/machincast/issues/24) ; None pour
	un sonore."""
	plan: "Plan | None" = None
	"""Ce que l'antenne fera d'un fichier de durée connue, montré par sa frise
	(https://github.com/dascritch/machincast/issues/224) ; None pour un stream, ou sans durée."""
	input_device: str | None = None
	"""Le périphérique d'une entrée audio, pour le stream de son feed (https://github.com/dascritch/machincast/issues/732) ;
	None sinon."""
	buffer: float | None = None
	"""La mémoire tampon d'un stream, en secondes : celle de son feed ; None : STREAM_BUFFER
	(https://github.com/dascritch/machincast/issues/803)."""
	authentication: Authentication | None = None
	"""L'authentification du feed du stream, son secret en clair (https://github.com/dascritch/machincast/issues/804) ;
	None : aucune."""
	sound: Sound | None = None
	"""Un son calculé (https://github.com/dascritch/machincast/issues/1006) ; None pour tout autre."""
	fallback_urls: tuple[str, ...] = ()
	"""Les adresses de secours du feed, essayées dans l'ordre quand l'adresse ne donne aucun son
	(https://github.com/dascritch/machincast/issues/805)."""

	@property
	def addresses(self) -> tuple[str, ...]:
		"""Son adresse, puis celles de secours de son feed."""
		return (self.address, *self.fallback_urls)

	@property
	def buffered(self) -> bool:
		"""Un stream reçu par le réseau, qui a une mémoire tampon : ni l'antenne, ni une entrée audio, ni un son calculé."""
		return (self.stream) and (self.on_air is None) and (self.input_device is None) and (self.sound is None)

	@property
	def buffer_target(self) -> float | None:
		"""Les secondes de sa mémoire tampon ; None sans elle."""
		if not self.buffered:
			return None
		return (self.buffer) or (float(STREAM_BUFFER))

	@property
	def live(self) -> bool:
		"""Une source en direct, l'antenne, un stream ou une entrée audio : ni pause, ni « Recommencer »."""
		return self.stream

	@property
	def recorded(self) -> bool:
		"""Un fichier ou un son calculé : en lecture, sa position avance toujours."""
		return (not self.stream) or (self.sound is not None)


class Player:
	"""La lecture de la pré-écoute : un seul sonore à la fois, sur le périphérique de pré-écoute, par un port
	(machincast.interface.playback_port), sans GStreamer."""

	def __init__(self, output: AudioOutput, device: str, audio: Audio | None = None, *, port: PlaybackPort) -> None:
		self.output = output
		self.device = device
		self.port = port
		self.audio = audio
		"""Les réglages audio du poste, pour capter une entrée audio (https://github.com/dascritch/machincast/issues/732)."""
		self.source: Source | None = None
		self.playback: Playback | None = None
		"""La lecture ouverte, en lecture ou en pause."""
		self.state = "stopped"
		self.levels: list[float] = []
		"""Niveau RMS de chaque canal, en décibels ; vide à l'arrêt."""
		self.peaks: list[float] = []
		"""Crête de chaque canal, en décibels, pour le bargraph du VU-mètre, comme celui de l'imprévu vers un flux
		(https://github.com/dascritch/machincast/issues/796) ; vide à l'arrêt."""
		self.error: str | None = None
		self.notice: str | None = None
		"""Ce que la fenêtre dit sans erreur : l'adresse de secours jouée, et pourquoi
		(https://github.com/dascritch/machincast/issues/805)."""
		self.address_rank = 0
		"""Le rang de l'adresse jouée parmi celles de la source : la sienne, puis celles de secours de son feed."""
		self._diagnosis: Diagnosis | None = None
		"""Le diagnostic réseau d'une connexion ratée, en cours : il précise self.error
		(https://github.com/dascritch/machincast/issues/803)."""
		self.codec: str | None = None
		self.bitrate: int | None = None
		"""Débit annoncé par les tags, en bits par seconde."""
		self.frequency: int | None = None
		self.channels: int | None = None
		self.as_on_air = False
		"""Ne jouer que la partie jouée à l'antenne, au volume de ses fondus
		(https://github.com/dascritch/machincast/issues/224)."""
		self.volume = 1.0
		"""Volume de la lecture, de 0 à 1 : plein, sauf écouté comme à l'antenne."""
		self.last_position: float | None = None
		"""La dernière position relevée pendant la lecture, gardée après l'arrêt."""
		self.clock = time.monotonic
		self._started_at: float | None = None
		"""L'ouverture de la lecture, tant qu'elle n'a pas reçu de son ; None sinon."""
		self._pending_seek: float | None = None
		"""Un déplacement demandé avant que la lecture ait reçu du son, en secondes : appliqué dès qu'elle en a."""
		self._relaunches = 0
		self._moved: tuple[float | None, float] = (None, 0.0)
		"""La dernière position de la lecture, et l'instant où elle y est arrivée, ou celui du dernier départ."""

	def load(self, source: Source | None) -> None:
		self.halt()
		self.last_position = None
		self._relaunches = 0
		self.source = source
		# Dans le journal, que l'achèvement d'un rapport de crash reprend
		# (https://github.com/dascritch/machincast/issues/413).
		if source is not None:
			log.info(_("pre-listen: {title} ({address})").format(title=source.title, address=source.address))
		self.error, self._diagnosis, self.notice, self.address_rank = None, None, None, 0
		self.codec, self.bitrate, self.frequency, self.channels = None, None, None, None

	def change_output(self, device: str) -> None:
		self.halt()
		self.device = device

	def active(self) -> bool:
		return self.playback is not None

	def read(self) -> None:
		"""Démarre ou reprend la lecture du sonore, ouverte au premier appel ; l'erreur est gardée dans self.error."""
		if self.source is None:
			return
		if (not self.source.stream) and (not Path(self.source.address).is_file()):
			self.error = _("file not found, {address}").format(address=self.source.address)
			return
		since_start = self.playback is None
		if (since_start) and (self.error is not None):
			# Relancer après un échec repart de la première adresse (https://github.com/dascritch/machincast/issues/805).
			self.address_rank, self.notice = 0, None
		self._start(self.source, since_start=since_start)

	def _start(self, source: Source, *, since_start: bool) -> None:
		plan = self._on_air_plan()
		try:
			if self.playback is None:
				self.error = None
				self.playback = self._open(source)
			if plan is not None:
				self._set_volume(plan.volume(plan.start_marker()))
			self.playback.play()
		except Unavailable as error:
			self.halt()
			self.error = str(error)
			return
		self.state = "playing"
		self._moved = (None, self.clock())
		if since_start:
			self._started_at = self.clock()
		if (plan is not None) and (since_start):
			self.put_to(plan.start_marker())

	def _open(self, source: Source) -> Playback:
		destination = Destination(self.output, self.device)
		if source.sound is not None:
			return self.port.sound(source.sound, destination)
		if source.on_air is not None:
			return self.port.on_air(source.on_air, destination)
		if source.input_device is not None:
			listening = (self.audio) or (Audio(output=self.output, device=None, preview=self.device))
			return self.port.input(listening, source.input_device, destination)
		if source.buffer_target is not None:
			return self.port.stream(
				self.address(), destination, buffer=source.buffer_target, authentication=source.authentication
			)
		return self.port.file(Path(source.address), destination)

	def pause(self) -> None:
		if self.playback is not None:
			self.playback.pause()
			self.state = "paused"

	def halt(self) -> None:
		if self.playback is not None:
			self.playback.close()
		self.playback = None
		self.state = "stopped"
		self.levels = []
		self.peaks = []
		self._started_at = None
		self._pending_seek = None

	def put_to(self, position: float) -> None:
		"""Va à cette position du fichier, en secondes ; écouté comme à l'antenne, dans sa partie jouée."""
		duration = self.duration()
		if (self.playback is None) or (duration is None):
			return
		plan = self._on_air_plan()
		if plan is not None:
			de, a = plan.part()
			position = max(de, min(a, position))
		self._seek(self.playback, max(0.0, min(duration, position)))

	def _seek(self, playback: Playback, position: float) -> None:
		"""Sans son reçu, le déplacement serait perdu : il attend que la lecture en ait, relance comprise
		(https://github.com/dascritch/machincast/issues/504)."""
		self._pending_seek = None
		if not playback.seek(position):
			self._pending_seek = position

	def position(self) -> float | None:
		if self.playback is None:
			return None
		return self.playback.position()

	def duration(self) -> float | None:
		"""Durée du fichier selon sa lecture, sinon celle de la base ; aucune pour un stream."""
		if (self.source is None) or (self.source.stream):
			return None
		found = None
		if self.playback is not None:
			found = self.playback.duration()
		return (found) or (self.source.duration)

	def predecoded(self) -> float | None:
		"""Secondes de son reçues d'avance par un stream, d'après le remplissage de son tampon ; None pour un fichier,
		l'antenne ou une entrée audio, qui ne reçoivent rien d'avance, ou si la lecture ne le dit pas."""
		source = self.source
		if (self.playback is None) or (source is None) or (source.buffer_target is None):
			return None
		filling = self.playback.filling()
		if filling is None:
			return None
		return filling * source.buffer_target

	def bitrate_in_kbits(self) -> str | None:
		"""« 320 kbit/s » des tags, sinon « ≈ 705 kbit/s » d'après la taille du fichier sur sa durée."""
		if self.bitrate is not None:
			return f"{round(self.bitrate / 1000)} kbit/s"
		duration = self.duration()
		if (self.source is None) or (self.source.stream) or (not duration):
			return None
		try:
			size = Path(self.source.address).stat().st_size
		except OSError:
			return None
		return f"≈ {round(size * 8 / duration / 1000)} kbit/s"

	def read_off(self) -> None:
		"""Les nouvelles de la lecture : niveaux, tags, format, fin et erreurs."""
		if self.playback is None:
			return
		if self._blocked(self.playback):
			self._relaunch()
			return
		if self._mute(self.source):
			self.halt()
			self.error = MUTE.format(device=self.device)
			log.warning(_("pre-listen: {error}").format(error=self.error))
			return
		if (self._pending_seek is not None) and (self._started_at is None):
			self._seek(self.playback, self._pending_seek)
		try:
			while (self.playback is not None) and ((news := self.playback.read()) is not None):
				self._take(news)
		except PlaybackFailure as error:
			self.halt()
			if self._next_address(error):
				self.read()
				return
			self.error = self._explain(error)
			return
		self._follow_played_part()

	def _take(self, news: News) -> None:
		match news:
			case Reading(levels=levels, peaks=peaks):
				self.levels, self.peaks = levels, peaks
			case Tags(codec=codec, bitrate=bitrate):
				self.codec = (codec) or (self.codec)
				self.bitrate = (bitrate) or (self.bitrate)
			case Format(frequency=frequency, channels=channels):
				self.frequency, self.channels = frequency, channels
			case End():
				self.halt()

	def _explain(self, failure: PlaybackFailure) -> str:
		"""L'erreur d'un stream qui ne se connecte pas : son adresse, et le code HTTP et son message, ou ce que le réseau en
		dit, que Diagnosis cherche à part (https://github.com/dascritch/machincast/issues/803)."""
		source = self.source
		if (source is None) or (not source.buffered):
			return str(failure)
		if failure.status is not None:
			return CONNECTION_FAILED.format(address=self.address(), error=failure.status)
		self._diagnosis = Diagnosis(self.address(), str(failure).rstrip("."))
		return CONNECTION_FAILED.format(address=self.address(), error=SEARCHING)

	def address(self) -> str:
		"""L'adresse jouée : celle de la source, ou une de secours de son feed."""
		assert self.source is not None
		return self.source.addresses[min(self.address_rank, len(self.source.addresses) - 1)]

	def _next_address(self, failure: PlaybackFailure) -> bool:
		"""Une adresse qui n'a donné aucun son laisse la place à la suivante du feed, comme dans Machin player
		(https://github.com/dascritch/machincast/issues/805) ; faux s'il n'en reste pas, ou si du son est arrivé."""
		source = self.source
		position = (self.last_position) or (0.0)
		if (source is None) or (not source.buffered) or (position > 0):
			return False
		following = self.address_rank + 1
		if following >= len(source.addresses):
			return False
		reason = (failure.status) or (str(failure).rstrip("."))
		self.notice = FALLBACK_PLAYED.format(address=source.addresses[following], failed=self.address(), reason=reason)
		self.address_rank = following
		return True

	def follow_diagnosis(self) -> None:
		"""Le verdict du diagnostic réseau, dès qu'il est là."""
		diagnosis, source = self._diagnosis, self.source
		if (diagnosis is None) or (diagnosis.result is None) or (source is None):
			return
		self.error = CONNECTION_FAILED.format(address=self.address(), error=diagnosis.result)
		self._diagnosis = None

	def _blocked(self, playback: Playback) -> bool:
		"""La lecture d'un fichier n'a pas reçu de son GUARD_DELAY après son ouverture, en lecture comme en pause, sans
		erreur ni fin : elle ne jouera rien. Jamais une fois qu'elle en a reçu, ni pour un stream ou l'écoute de
		l'antenne."""
		source = self.source
		if (self._started_at is None) or (source is None) or (source.stream):
			return False
		if playback.started():
			self._started_at = None
			return False
		return self.clock() - self._started_at >= GUARD_DELAY

	def _mute(self, source: Source | None) -> bool:
		"""En lecture, la position n'avance plus depuis MUTE_DELAY. Un direct n'y est pas soumis : sa position ne dit rien
		du son qu'il reçoit."""
		position = self.position()
		if position != self._moved[0]:
			self._moved = (position, self.clock())
		if (source is None) or (not source.recorded) or (self.state != "playing"):
			return False
		return self.clock() - self._moved[1] >= MUTE_DELAY

	def _relaunch(self) -> None:
		"""Relance un lecteur bloqué dans une nouvelle lecture, dans l'état demandé, lecture ou pause, avec le
		déplacement qui attendait ; RELAUNCHES fois au plus, puis le signale."""
		target, seek = self.state, self._pending_seek
		self.halt()
		if self._relaunches >= RELAUNCHES:
			self.error = BLOCKED.format(delay=decimal(f"{GUARD_DELAY:g}"), relaunches=RELAUNCHES)
			log.warning(_("pre-listen: {error}").format(error=self.error))
			return
		self._relaunches += 1
		log.warning(
			_("pre-listen: no sound {delay} s after its start, playback relaunched ({count}/{relaunches})").format(
				delay=decimal(f"{GUARD_DELAY:g}"), count=self._relaunches, relaunches=RELAUNCHES
			)
		)
		self.read()
		if target == "paused":
			self.pause()
		if seek is not None:
			self._pending_seek = seek

	def _on_air_plan(self) -> "Plan | None":
		"""Le plan du fichier, s'il est écouté comme à l'antenne ; None sinon."""
		if (not self.as_on_air) or (self.source is None) or (self.source.on_air is not None):
			return None
		return self.source.plan

	def _set_volume(self, volume: float) -> None:
		self.volume = volume
		if self.playback is not None:
			self.playback.set_volume(volume)

	def _follow_played_part(self) -> None:
		"""Note la position ; écouté comme à l'antenne, règle le volume de l'enveloppe, et s'arrête à la fin de la
		partie jouée. Sinon, le volume est plein."""
		position = self.position()
		if (self.state == "playing") and (position is not None):
			self.last_position = position
		plan = self._on_air_plan()
		if plan is None:
			if self.volume != 1.0:
				self._set_volume(1.0)
			return
		if (position is None) or (self.state != "playing"):
			return
		_de, a = plan.part()
		if (a < plan.duration) and (position >= a):
			self.halt()
			return
		self._set_volume(plan.volume(position))
