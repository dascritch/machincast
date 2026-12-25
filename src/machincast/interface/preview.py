"""Pré-écoute d'un sonore (https://github.com/dascritch/machincast/issues/116,
https://github.com/dascritch/machincast/issues/29, spec § 8.3).

Une fenêtre indépendante, une seule pour toute l'interface (MainWindow.preecoute) : la fiche d'un sonore
y envoie son sonore, qui remplace le précédent, à l'arrêt ; le menu « Affichage » l'ouvre sans sonore, pour choisir
sa sortie. Son lecteur (Player) ouvre une lecture par un port (machincast.interface.playback_port), et la relève par un
minuteur de Qt : rien ne bloque l'interface.

- Sortie : le périphérique de pré-écoute de la configuration (audio.preview), sur la sortie de l'antenne
  (audio.output), jamais le périphérique de l'antenne. Le choix liste les périphériques du poste (peripheriques), celui
  de l'antenne grisé ; un périphérique configuré mais absent reste proposé. Le choix s'enregistre dans le fichier de
  configuration (write_preview), qui garde ses commentaires, et arrête la lecture en cours.
- Lecteur (https://github.com/dascritch/machincast/issues/732) : « ▶ Lecture », un triangle vert devant le mot, de la
  taille d'un bouton « Pré-écoute », caché pendant la lecture ; « ⏹ Arrêt » à sa place. Pour un fichier, l'arrêt garde
  la position : « ▶ Lecture » reprend, et « ↺ Recommencer », à côté, relance du début. Une source en direct, l'antenne,
  un stream ou une entrée audio, n'a pas de pause : l'arrêt la coupe, la lecture reprend au présent, sans
  « Recommencer ». La fin du fichier ramène au début, à l'arrêt ; une erreur aussi, et elle est signalée. Le temps
  s'écrit dans la police des décomptes (machincast.counter_font).
- Lecteur bloqué (https://github.com/dascritch/machincast/issues/504) : avec GStreamer 1.28.2, playbin3 ne démarre
  parfois jamais, sans erreur ni fin. decodebin3 ne crée pas de décodeur, et la sortie attend un son qui ne vient pas
  (environ une lecture sur cent d'un FLAC d'une seconde, sous charge). Comme une voie de l'antenne
  (https://github.com/dascritch/machincast/issues/281), un fichier dont la lecture n'a pas reçu de son
  GUARD_DELAY après son ouverture est relancé dans une nouvelle lecture, dans l'état demandé, lecture ou pause,
  RELAUNCHES fois au plus, puis signalé. Le journal note chaque relance. Un déplacement demandé avant que la lecture ait
  reçu du son attend qu'elle en ait, au lieu d'être perdu. Un stream, qui a son propre délai de connexion, et l'écoute de l'antenne n'y sont pas soumis.
- Frise d'un fichier (machincast.interface.timeline, https://github.com/dascritch/machincast/issues/224) : elle tient
  lieu de barre de position, pendant la lecture ou sa pause, et montre sa forme d'onde, calculée en tâche de fond à
  l'ouverture, ses silences et ses crossfades enregistrés, et la partie jouée à l'antenne. « Début joué » et « Fin
  jouée » y placent la lecture, en la lançant au besoin. Écouté comme à l'antenne, le fichier n'est joué que de sa
  partie jouée, au volume de l'enveloppe de la diffusion, réglé à chaque relève : il commence au début de la partie
  jouée, et s'arrête à sa fin. Un stream n'a ni frise ni barre de position.
- VU-mètre : le niveau RMS de chaque canal, par l'élément level de GStreamer, en décibels, et sa crête, en bargraph
  par-dessus, comme l'onglet Antenne et l'imprévu vers un flux (machincast.interface.vu_meter,
  https://github.com/dascritch/machincast/issues/796).
- Informations : format (codec), débit (celui des tags, sinon la taille du fichier sur sa durée), échantillonnage,
  canaux, et pour un stream, les secondes pré-décodées : le son reçu d'avance, que GStreamer garde en mémoire.

L'écoute de l'antenne (https://github.com/dascritch/machincast/issues/24), par le VU-mètre de l'onglet Antenne ou le
bouton « Pré-écoute » de la fenêtre, a pour titre « en cours : » et le texte public du sonore en cours
(https://github.com/dascritch/machincast/issues/223).

Le stream d'un feed d'entrée audio, d'adresse « input: » et son périphérique, se pré-écoute en captant l'entrée
(https://github.com/dascritch/machincast/issues/732), comme un direct.
"""

import dataclasses
import logging
import math
import time
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path

import psycopg
import tomlkit
from psycopg.rows import TupleRow
from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (
	QCloseEvent,
	QColor,
	QIcon,
	QPainter,
	QPixmap,
	QPolygonF,
	QShowEvent,
	QStandardItemModel,
)
from PySide6.QtWidgets import QVBoxLayout, QWidget

from machincast import created_files
from machincast.configuration import Audio, AudioOutput, Crossfades
from machincast.devices import Device, input_device
from machincast.i18n import _, decimal, whole
from machincast.interface import display, preferences, scrolling
from machincast.interface.connection_error import Diagnosis
from machincast.interface.fine_settings import FineSettings
from machincast.interface.level_reading import Reading
from machincast.interface.live_wave import LiveWave
from machincast.interface.monitor import port_name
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
from machincast.interface.queries import sounds as queries
from machincast.interface.sound_ports import SoundPorts
from machincast.interface.timeline import Plan, Timeline, WaveShape, sound_plan
from machincast.interface.ui.preview import Ui_PreviewWindow
from machincast.interface.vu_meter import VuMeter
from machincast.shared.feed_access import Authentication, fallback_urls, read_authentication, without_key
from machincast.shared.result import Err, Ok
from machincast.unavailable import Unavailable

READING = 50
"""Millisecondes entre deux relèves de la lecture et de l'affichage."""
STREAM_BUFFER = 5
"""Secondes de son qu'un stream sans feed reçoit d'avance ; celui d'un feed, la mémoire tampon du feed
(https://github.com/dascritch/machincast/issues/803)."""
CONNECTION_FAILED = _("connection to {address} failed: {error}")
FALLBACK_PLAYED = _("Fallback address played: {address} ({failed}: {reason})")
SEARCHING = _("looking for the cause…")
OPENING_WIDTH = 700
"""Pixels de large à l'ouverture, pour lire la frise et y placer la lecture : les autres contrôles tiennent dans moins
(https://github.com/dascritch/machincast/issues/1052)."""
GUARD_DELAY = 2.0
"""Secondes laissées à un fichier pour que sa lecture démarre (état PLAYING) : il y faut d'ordinaire moins de 0,1 s,
même sous charge ; au-delà, le lecteur est bloqué (https://github.com/dascritch/machincast/issues/504)."""
RELAUNCHES = 2
"""Relances d'un lecteur bloqué, avant de signaler la lecture impossible."""
BLOCKED = _("no sound {delay} s after its start, after {relaunches} relaunches")
BROADCAST = _("(broadcast)")
"""Ce qui suit, grisé dans le choix de sortie, le nom du périphérique de la diffusion."""
PLAY_GREEN = QColor("#2e9e44")
"""Le vert du triangle de « Lecture » (https://github.com/dascritch/machincast/issues/732)."""
PLAY_ICON_SIZE = 16
"""Le côté des icônes de « Lecture » et d'« Arrêt », en pixels."""
ICON_MARGIN = 1
"""Le blanc autour du triangle et du carré : le côté du carré est la hauteur du triangle."""
STOP_GREY = QColor("#4a4a4a")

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
	plan: Plan | None = None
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
	fallback_urls: tuple[str, ...] = ()
	"""Les adresses de secours du feed, essayées dans l'ordre quand l'adresse ne donne aucun son
	(https://github.com/dascritch/machincast/issues/805)."""

	@property
	def addresses(self) -> tuple[str, ...]:
		"""Son adresse, puis celles de secours de son feed."""
		return (self.address, *self.fallback_urls)

	@property
	def buffered(self) -> bool:
		"""Un stream reçu par le réseau, qui a une mémoire tampon : ni l'antenne, ni une entrée audio."""
		return (self.stream) and (self.on_air is None) and (self.input_device is None)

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


def write_preview(path: Path, identifier: str) -> None:
	"""audio.preview dans le fichier de configuration, qui garde ses commentaires et ses autres réglages."""
	document = tomlkit.parse(path.read_text(encoding="utf-8"))
	preferences.write_audio(document, None, None, identifier)
	created_files.write_text(path, tomlkit.dumps(document))


def read_source(
	connection: psycopg.Connection[TupleRow], sound: int, defects: Crossfades | None = None, key: str | None = None
) -> Source | None:
	"""Le fichier ou l'adresse du sonore, ce qui le nomme, et pour un fichier, le plan de sa frise, ses crossfades non
	paramétrés pris dans defauts ; pour le stream d'un feed, son authentification, son secret déchiffré par la clé
	(https://github.com/dascritch/machincast/issues/804), vide si elle ne le déchiffre pas ; None s'il n'est plus en
	base."""
	with connection.transaction():
		line = queries.preview_row(connection, sound)
	if line is None:
		return None
	sound_type, location, url, artist, title, duration, interval, *details, feed_buffer, properties = line
	stream = sound_type == "stream"
	address = str((location) or (""))
	if stream:
		address = str((url) or (""))
	name = display.sound_name(artist, title, location, url)
	device = None
	if stream:
		device = input_device(address)
	seconds = None
	if duration is not None:
		seconds = float(str(duration))
	plan = None
	if (not stream) and (isinstance(interval, timedelta)):
		detected_start, detected_end, detection, start_crossfade, end_crossfade, audited = details
		plan = sound_plan(
			interval,
			_interval(detected_start),
			_interval(detected_end),
			detection_silences=bool(detection),
			start_crossfade=_interval(start_crossfade),
			end_crossfade=_interval(end_crossfade),
			defects=(defects) or (Crossfades()),
			audited=bool(audited),
		)
	buffer = None
	if isinstance(feed_buffer, timedelta):
		buffer = feed_buffer.total_seconds()
	match read_authentication(connection, properties, key):
		case Ok(value=value):
			authentication = value
		case Err(error=error):
			log.warning(str(error))
			authentication = without_key(properties)
	return Source(
		name,
		address,
		stream,
		seconds,
		plan=plan,
		input_device=device,
		buffer=buffer,
		authentication=authentication,
		fallback_urls=fallback_urls(properties),
	)


def source_text(source: Source) -> str:
	"""Ce que la fenêtre dit de la source : son fichier, l'adresse de son stream, ou l'entrée audio qu'elle capte
	(https://github.com/dascritch/machincast/issues/732)."""
	if source.input_device is not None:
		return _("Audio input: {device}").format(device=source.input_device)
	return source.address


def play_icon() -> QIcon:
	"""Le triangle vert de « Lecture » (https://github.com/dascritch/machincast/issues/732)."""
	image = QPixmap(PLAY_ICON_SIZE, PLAY_ICON_SIZE)
	image.fill(Qt.GlobalColor.transparent)
	with QPainter(image) as painter:
		painter.setRenderHint(QPainter.RenderHint.Antialiasing)
		painter.setPen(Qt.PenStyle.NoPen)
		painter.setBrush(PLAY_GREEN)
		size, margin = PLAY_ICON_SIZE, ICON_MARGIN
		painter.drawPolygon(
			QPolygonF(
				[QPointF(margin + 1, margin), QPointF(size - margin, size / 2), QPointF(margin + 1, size - margin)]
			)
		)
	return QIcon(image)


def stop_icon() -> QIcon:
	"""Le carré d'« Arrêt », de côté la hauteur du triangle de « Lecture »
	(https://github.com/dascritch/machincast/issues/732)."""
	image = QPixmap(PLAY_ICON_SIZE, PLAY_ICON_SIZE)
	image.fill(Qt.GlobalColor.transparent)
	side = PLAY_ICON_SIZE - 2 * ICON_MARGIN
	with QPainter(image) as painter:
		painter.setPen(Qt.PenStyle.NoPen)
		painter.setBrush(STOP_GREY)
		painter.drawRect(QRectF(ICON_MARGIN, ICON_MARGIN, side, side))
	return QIcon(image)


def _interval(value: object) -> timedelta | None:
	if isinstance(value, timedelta):
		return value
	return None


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
		if since_start:
			self._started_at = self.clock()
		if (plan is not None) and (since_start):
			self.put_to(plan.start_marker())

	def _open(self, source: Source) -> Playback:
		destination = Destination(self.output, self.device)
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

	def _on_air_plan(self) -> Plan | None:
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


ONGOING = _("ongoing: ")
"""Début du titre de l'écoute de l'antenne, suivi du texte public du sonore en cours."""


class PreviewWindow(QWidget):
	"""La fenêtre de pré-écoute : indépendante, elle ne se ferme pas avec la fiche qui l'a ouverte. L'interface l'ouvre
	sans fenêtre parente, comme une fenêtre à part (https://github.com/dascritch/machincast/issues/325)."""

	changed_listening = Signal(bool)
	"""L'écoute de l'antenne commence (vrai) ou cesse (faux) : lecture lancée, arrêtée, fenêtre fermée ou autre
	sonore (https://github.com/dascritch/machincast/issues/256)."""

	saved = Signal(int)
	"""Le tableau des réglages fins a écrit ceux de ce sonore : sa fiche ouverte est périmée."""

	closed = Signal()
	"""La fenêtre se ferme, ses réglages enregistrés."""

	requested_check = Signal(int)
	"""Le tableau des réglages fins demande la vérification complète du sonore, pour que sa lecture revienne aux
	silences que mesure l'indexeur (https://github.com/dascritch/machincast/issues/823)."""

	def __init__(
		self,
		connection: psycopg.Connection[TupleRow],
		audio: Audio,
		configuration: Path | None = None,
		parent: QWidget | None = None,
		secrets_key: str | None = None,
		*,
		sound_ports: SoundPorts,
	) -> None:
		super().__init__(parent, Qt.WindowType.Window)
		self.wave_port = sound_ports.waves
		self.sound_cards = sound_ports.sound_cards
		self.connection = connection
		self.secrets_key = secrets_key
		"""La clé parameters.key, qui déchiffre l'authentification d'un feed (https://github.com/dascritch/machincast/issues/804)."""
		self.audio = audio
		self.configuration = configuration
		self.ui = Ui_PreviewWindow()
		self.ui.setupUi(self)
		self.vu_meter = VuMeter(self.ui.vu_meter_place)
		self.ui.vu_meter_place.setMinimumHeight(48)
		self.ui.vu_meter_place.setMaximumHeight(56)
		arrangement = QVBoxLayout(self.ui.vu_meter_place)
		arrangement.setContentsMargins(0, 0, 0, 0)
		arrangement.addWidget(self.vu_meter)
		self.timeline = Timeline(self.ui.timeline_place)
		timeline_layout = QVBoxLayout(self.ui.timeline_place)
		timeline_layout.setContentsMargins(0, 0, 0, 0)
		timeline_layout.addWidget(self.timeline)
		# La forme d'onde du direct, à la place de la frise, dans le moniteur de l'antenne
		# (https://github.com/dascritch/machincast/issues/531).
		self.live_wave = LiveWave(self.ui.timeline_place)
		timeline_layout.addWidget(self.live_wave)
		self.live_wave.hide()
		self.fine = FineSettings(connection, self)
		self.ui.arrangement.insertWidget(self.ui.arrangement.indexOf(self.ui.timeline_area) + 1, self.fine)
		self.fine.changed.connect(self._show_plan)
		self.fine.requested_check.connect(self.requested_check)
		self.fine.saved.connect(self.saved)
		self.fine.locked.connect(self._lock_sliders)
		self.timeline.moved_slider.connect(self.fine.put_slider)
		self.shape: WaveShape | None = None
		"""La forme d'onde du fichier, calculée en tâche de fond (https://github.com/dascritch/machincast/issues/224)."""
		self.player = Player(audio.output, audio.preview, audio, port=sound_ports.playback)
		self._fill_outputs()
		self.ui.output.currentIndexChanged.connect(self._change_output)
		# Les commandes et le temps (https://github.com/dascritch/machincast/issues/732).
		self.ui.playback.setIcon(play_icon())
		self.ui.stop.setIcon(stop_icon())
		self.ui.time.setFont(display.counter(self.ui.time.font(), 1.4))
		self.ui.playback.clicked.connect(self._play)
		self.ui.stop.clicked.connect(self._stop)
		self.ui.restart.clicked.connect(self._restart)
		self.timeline.placed.connect(self._put)
		self.ui.played_start.clicked.connect(lambda: self._go_to_marker(start=True))
		self.ui.played_end.clicked.connect(lambda: self._go_to_marker(start=False))
		self.ui.as_on_air.toggled.connect(self._listen_as_on_air)
		# « Écouter comme à l'antenne » est cochée à l'ouverture, et le bouton des paramètres fins se range à sa gauche
		# (https://github.com/dascritch/machincast/issues/823).
		self.player.as_on_air = self.ui.as_on_air.isChecked()
		self.ui.markers.insertWidget(self.ui.markers.indexOf(self.ui.as_on_air), self.fine.header)
		self._reading = QTimer(self)
		self._reading.setInterval(READING)
		self._reading.timeout.connect(self._refresh)
		self._reading.start()
		self.on_air = False
		"""La fenêtre écoute l'antenne : son titre suit le texte public du sonore en cours."""
		self._announced_listening = False
		self.preview(None)
		# Ses paramètres fins dépliés, elle peut dépasser un petit écran : elle défile alors.
		scrolling.Fitted(self, OPENING_WIDTH)

	def on_air_listening(self) -> bool:
		"""L'antenne est chargée, et sa lecture lancée, ou en pause."""
		return (self.on_air) and (self.player.active())

	def halt(self) -> None:
		"""Arrête la lecture, comme le bouton « ⏹ »."""
		self._halt()

	def preview(self, sound: int | None) -> None:
		"""Le sonore à pré-écouter, à l'arrêt, à la place du précédent ; None : aucun."""
		self.on_air = False
		source = None
		if sound is not None:
			source = read_source(self.connection, sound, preferences.crossfades(), self.secrets_key)
		self.player.load(source)
		self._show_timeline(source)
		self.fine.load(sound, preferences.crossfades())
		self.setWindowTitle(_("Pre-listen"))
		self.ui.source.setText(display.EMPTY)
		if source is not None:
			self.setWindowTitle(_("Pre-listen: {title}").format(title=source.title))
			self.ui.source.setText(source_text(source))
		self.ui.message.clear()
		self._refresh()

	def preview_source(self, source: Source) -> None:
		"""Une source qui n'est pas un sonore en base, à l'arrêt, à la place du précédent : le flux d'un feed tel que sa
		fiche le règle, même pas encore enregistré (https://github.com/dascritch/machincast/issues/803)."""
		self.on_air = False
		self.player.load(source)
		self._show_timeline(source)
		self.setWindowTitle(_("Pre-listen: {title}").format(title=source.title))
		self.ui.source.setText(source_text(source))
		self.ui.message.clear()
		self._refresh()

	def listen_on_air(self, public_text: str | None, *, launch: bool = False) -> None:
		"""L'antenne, sur son port de monitoring, à la place du sonore précédent : à l'arrêt, ou lancée aussitôt. Le
		titre de la fenêtre est « en cours : » et le texte public du sonore en cours
		(https://github.com/dascritch/machincast/issues/223)."""
		name = port_name(self.audio)
		source = Source(_("On air"), _("On air: {name}").format(name=name), True, None, self.audio)
		self.player.load(source)
		self._show_timeline(source)
		self.on_air = True
		self.follow_on_air(public_text)
		self.ui.message.clear()
		if launch:
			self._play()
		self._refresh()

	def follow_on_air(self, public_text: str | None) -> None:
		"""Le texte public du sonore en cours a changé : le titre, et la ligne « Antenne » à la place des informations
		techniques (https://github.com/dascritch/machincast/issues/531), le suivent, tant que la fenêtre écoute
		l'antenne."""
		if self.on_air:
			self.setWindowTitle(f"{ONGOING}{(public_text) or (display.EMPTY)}")
			self.ui.source.setText((public_text) or (display.EMPTY))

	def _lock_sliders(self, locked: bool) -> None:  # noqa: FBT001  # signal de Qt : le booléen arrive par sa position
		"""Pendant la ré-analyse du sonore, la frise montre ses curseurs sans les laisser prendre
		(https://github.com/dascritch/machincast/issues/939)."""
		self.timeline.locked = locked

	def _show_plan(self, plan: Plan) -> None:
		"""La frise suit les réglages fins, même pas encore enregistrés, avec les curseurs de ses fondus."""
		self.timeline.display(plan, plan.duration)
		self.timeline.show_sliders(plan.sliders())
		if self.player.source is not None:
			self.player.source = dataclasses.replace(self.player.source, plan=plan)
		self.ui.range_.setText(plan.summary())

	def _show_timeline(self, source: Source | None) -> None:
		"""La frise d'un fichier, et le calcul de sa forme d'onde, lancé en tâche de fond ; rien pour un stream. Pour
		l'antenne, la forme d'onde du direct, sans temps, qui n'a pas de sens pour elle
		(https://github.com/dascritch/machincast/issues/531), mais avec « Lecture » et « Arrêt »
		(https://github.com/dascritch/machincast/issues/732), ni « Début joué », « Fin joué » et « Écouter comme à
		l'antenne » (https://github.com/dascritch/machincast/issues/604)."""
		self._halt_shape()
		file = (source is not None) and (not source.stream)
		on_air = (source is not None) and (source.on_air is not None)
		self.ui.timeline_area.setVisible((file) or (on_air))
		self.timeline.setVisible(not on_air)
		self.live_wave.setVisible(on_air)
		self.live_wave.clear()
		self.ui.time.setVisible(not on_air)
		self.fine.setVisible(file)
		for marker in (self.ui.played_start, self.ui.played_end, self.fine.header, self.ui.as_on_air):
			marker.setVisible(not on_air)
		plan = None
		duration = None
		if (source is not None) and (file):
			plan, duration = source.plan, source.duration
			self.shape = WaveShape(Path(source.address), duration, cache=preferences.waveform_cache())
			self.shape.start(self.wave_port)
		self.timeline.display(plan, duration)
		self.timeline.show_sliders({})
		self.fine.load(None, preferences.crossfades())
		self.timeline.show_shape(self.shape)
		summary = ""
		if plan is not None:
			summary = plan.summary()
		self.ui.range_.setText(summary)
		for command in (self.ui.played_start, self.ui.played_end, self.ui.as_on_air):
			command.setEnabled(plan is not None)

	def _halt_shape(self) -> None:
		if self.shape is not None:
			self.shape.halt()
		self.shape = None

	def closeEvent(self, event: QCloseEvent) -> None:
		"""Fermée, la fenêtre arrête sa lecture, puis sa relève : cachée, elle occupait sinon l'interface toutes les
		READING millisecondes, au détriment du VU-mètre de l'onglet Antenne
		(https://github.com/dascritch/machincast/issues/627)."""
		self.fine.save_changes()
		self.closed.emit()
		self._halt_shape()
		self.player.halt()
		self._refresh()
		self._reading.stop()
		super().closeEvent(event)

	def showEvent(self, event: QShowEvent) -> None:
		"""Rouverte, elle relève de nouveau son lecteur."""
		super().showEvent(event)
		if not self._reading.isActive():
			self._reading.start()

	def _fill_outputs(self) -> None:
		"""Le périphérique configuré d'abord, puis les autres du poste, dans leur ordre. Celui de la diffusion y est,
		grisé : il ne peut pas être choisi."""
		choice = self.ui.output
		found_list = self.sound_cards.outputs(self.audio.output)
		configured = None
		for p in found_list:
			if p.identifier == self.audio.preview:
				configured = p
				break
		name = _("{device} (not found)").format(device=self.audio.preview)
		if configured is not None:
			name = configured.name
		choice.addItem(name, self.audio.preview)
		model = choice.model()
		assert isinstance(model, QStandardItemModel)

		def add_device(device: Device) -> None:
			if device.identifier == self.audio.preview:
				return
			if device.identifier != self.audio.device:
				choice.addItem(device.name, device.identifier)
				return
			choice.addItem(f"{device.name} {BROADCAST}", device.identifier)
			line = model.item(choice.count() - 1)
			line.setEnabled(False)
			line.setToolTip(_("The broadcast device cannot be used for the pre-listen."))

		for device in found_list:
			add_device(device)

	def _change_output(self) -> None:
		identifier = str(self.ui.output.currentData())
		if identifier == self.audio.device:
			# Jamais la sortie de la diffusion, même choisie autrement qu'à la souris : retour à la précédente.
			self.ui.output.setCurrentIndex(self.ui.output.findData(self.player.device))
			self.ui.message.setText(_("The broadcast device cannot be used for the pre-listen."))
			return
		self.player.change_output(identifier)
		text = _("Pre-listen output changed for this session.")
		if self.configuration is not None:
			try:
				write_preview(self.configuration, identifier)
			except OSError as error:
				text = _("Pre-listen output not saved in {configuration}: {error}").format(
					configuration=self.configuration, error=error
				)
			else:
				text = _("Pre-listen output saved in {configuration}.").format(configuration=self.configuration)
		self.ui.message.setText(text)
		self._refresh()

	def _play(self) -> None:
		"""Lance la lecture, ou la reprend où l'arrêt l'a laissée."""
		self.ui.message.clear()
		self.player.read()
		self._refresh()

	def _stop(self) -> None:
		"""Arrête la lecture : un fichier garde sa position, une source en direct est coupée."""
		source = self.player.source
		if (source is not None) and (not source.live) and (self.player.state == "playing"):
			self.player.pause()
		else:
			self.player.halt()
		self._refresh()

	def _restart(self) -> None:
		"""Relance la lecture du fichier depuis son début."""
		self.player.halt()
		self._play()

	def _halt(self) -> None:
		self.player.halt()
		self._refresh()

	def _put(self, position: float) -> None:
		self.player.put_to(position)
		self._refresh()

	def _go_to_marker(self, *, start: bool) -> None:
		"""« Début joué » ou « Fin jouée » : la lecture y va, lancée au besoin."""
		source = self.player.source
		if (source is None) or (source.plan is None):
			return
		marker = source.plan.end_marker()
		if start:
			marker = source.plan.start_marker()
		if self.player.state != "playing":
			self.ui.message.clear()
			self.player.read()
		self.player.put_to(marker)
		self._refresh()

	def _listen_as_on_air(self, ticked: bool) -> None:  # noqa: FBT001  # signal de Qt : le booléen arrive par sa position
		self.player.as_on_air = ticked
		self._refresh()

	def _refresh(self) -> None:
		player = self.player
		player.read_off()
		player.follow_diagnosis()
		if self.on_air_listening() != self._announced_listening:
			self._announced_listening = self.on_air_listening()
			self.changed_listening.emit(self._announced_listening)
		ui = self.ui
		source = player.source
		if player.error is not None:
			ui.message.setText(_("Playback impossible: {error}").format(error=player.error))
		if (player.error is None) and (player.notice is not None):
			ui.message.setText(player.notice)
		ui.playback.setEnabled(source is not None)
		# Lecture, caché pendant la lecture ; Arrêt à sa place ; Recommencer, en pause, pour un fichier seulement
		# (https://github.com/dascritch/machincast/issues/732).
		playing = player.state == "playing"
		ui.playback.setVisible(not playing)
		ui.stop.setVisible(playing)
		ui.stop.setEnabled(playing)
		ui.restart.setVisible((player.state == "paused") and (source is not None) and (not source.live))
		duration = player.duration()
		self.timeline.setEnabled((player.active()) and (duration is not None))
		ui.time.setText(self._time(duration))
		head = None
		if player.active():
			head = player.position()
		self.timeline.put_head(head)
		if (self.shape is not None) and (self.shape.read_off()):
			self.timeline.update()
		self.vu_meter.display(player.levels, player.peaks)
		if (self.on_air) and (player.active()):
			self.live_wave.add(player.levels)
		ui.format.setText((player.codec) or (display.EMPTY))
		ui.bitrate.setText((player.bitrate_in_kbits()) or (display.EMPTY))
		ui.sampling.setText(display.EMPTY)
		if player.frequency is not None:
			ui.sampling.setText(f"{whole(player.frequency)} Hz")
		# La mémoire tampon d'un stream, comme dans l'onglet Antenne (https://github.com/dascritch/machincast/issues/803) :
		# vide à l'arrêt, cachée pour tout le reste.
		target = None
		if source is not None:
			target = source.buffer_target
		level = None
		if target is not None:
			level = (player.predecoded()) or (0.0)
		ui.buffer_heading.setVisible(ui.buffer.show_level(level, target))

	def _time(self, duration: float | None) -> str:
		"""« 0:12 / 3:34 » pour un fichier ; la position seule pour un stream en lecture ; « — » sinon."""
		player = self.player
		position = player.position()
		if (player.source is None) or ((duration is None) and (position is None)):
			return display.EMPTY
		if duration is None:
			return display.duration(position)
		# Une durée se compte à la seconde entamée : un fichier de 0,998 seconde dure « 0:01 ».
		return f"{display.duration((position) or (0))} / {display.duration(math.ceil(duration))}"
