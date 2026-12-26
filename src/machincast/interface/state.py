"""État du binaire lecture, lu par sa socket d'état (https://github.com/dascritch/machincast/issues/23, spec § 5.4).

À la connexion, le binaire lecture envoie son dernier état, puis chaque nouvel état, dans le contrat des échanges avec
Machin player (machincast.shared.protocol, https://github.com/dascritch/machincast/issues/1090). Dans l'autre sens, l'interface n'envoie que des demandes d'interruption manuelle (envoyer,
https://github.com/dascritch/machincast/issues/104). Sans socket, ou quand elle se ferme, le binaire lecture est
considéré à l'arrêt, et StateClient retente la connexion toutes les RELANCE millisecondes. Un message illisible est
signalé dans le journal et ignoré.
"""

import logging
import socket
import struct
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from google.protobuf.message import DecodeError
from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtNetwork import QLocalSocket

from machincast.i18n import _
from machincast.shared.protocol import player_pb2 as contract
from machincast.shared.protocol.framing import Frames, TooLong, framed
from machincast.shared.protocol.reading import LONGEST_PUBLICATION, given, local, reference, wall, word

log = logging.getLogger(__name__)

RESTARTED = 1000
"""Délai entre deux tentatives de connexion à la socket d'état, en millisecondes."""


@dataclass(frozen=True)
class DisplayedSound:
	"""Le sonore en cours ou le prochain, tel que la socket d'état le décrit."""

	sound: int
	stream: bool
	artist: str | None
	title: str | None
	event: str | None
	location: str | None
	"""Chemin du fichier, ou adresse du stream."""
	start: datetime | None
	"""Début du passage en cours, ou début estimé du prochain."""
	duration: float | None
	"""En secondes ; None pour un stream."""
	estimated_end: datetime | None
	progress: float | None
	"""De 0 à 1, pour le sonore en cours ; None pour un stream."""
	healthy: bool | None
	"""Pour le prochain sonore ; None pour un stream, qui n'est pas testé."""
	position: float | None = None
	"""Secondes jouées, pour le sonore en cours."""
	id_event: int | None = None
	priority_event: str | None = None
	"""« special », « emission », « fil_musical » ou « secours » (https://github.com/dascritch/machincast/issues/228)."""
	start_event: datetime | None = None
	"""Début de l'occurrence de l'événement, en heure murale ; None pour un fil musical permanent
	(https://github.com/dascritch/machincast/issues/144)."""
	end_event: datetime | None = None
	"""Fin de l'occurrence ; None pour une occurrence sans fin."""
	sequence: str | None = None
	sequence_id: int | None = None
	bank: str | None = None
	id_bank: int | None = None
	public_text: str | None = None
	"""Ce que la page publique affiche du sonore en cours, masquage appliqué."""
	cut_by: str | None = None
	"""L'événement qui coupera le sonore en cours, à sa fin estimée (https://github.com/dascritch/machincast/issues/169)."""
	lender: str | None = None
	"""L'événement au nom de qui le sonore passe, quand il prête son nom à celui qui le joue
	(https://github.com/dascritch/machincast/issues/399)."""
	lender_id: int | None = None
	buffer_level: float | None = None
	"""Secondes dans la mémoire tampon du stream d'un feed en cours
	(https://github.com/dascritch/machincast/issues/351) ; None sans elle."""
	buffer_target: float | None = None
	"""Durée de cette mémoire tampon, en secondes."""

	@property
	def shown_event(self) -> str | None:
		"""L'événement qui le joue, au nom de celui qui lui prête le sien : « Continue, au nom de « Matinale » »
		(https://github.com/dascritch/machincast/issues/399)."""
		if (self.event is None) or (self.lender is None):
			return self.event
		return _("{event}, in the name of “{lender}”").format(event=self.event, lender=self.lender)


@dataclass(frozen=True)
class FollowingEvent:
	"""L'événement suivant, que Machin player avancerait à la demande
	(https://github.com/dascritch/machincast/issues/257). Début et fin en heure murale du poste."""

	id: int
	name: str
	priority: str
	start: datetime
	end: datetime | None


@dataclass(frozen=True)
class PlaybackState:
	state: str
	"""« diffusion », « blanc » ou « arret »."""
	ongoing: DisplayedSound | None = None
	next_: DisplayedSound | None = None
	upcoming: tuple[DisplayedSound, ...] = ()
	"""Les sonores prévus après le prochain, dans l'ordre (https://github.com/dascritch/machincast/issues/228)."""
	following_event: FollowingEvent | None = None
	outgoing: DisplayedSound | None = None
	"""Pendant un crossfade, le sonore sortant encore audible ; ongoing est alors l'entrant
	(https://github.com/dascritch/machincast/issues/955)."""


STOP = PlaybackState("stopped")
"""Le binaire lecture ne publie pas : socket absente, fermée, ou dernier message avant l'arrêt."""


def _sound(
	sound: contract.Sound,
	*,
	start: datetime | None,
	estimated_end: datetime | None,
	progress: float | None = None,
	position: float | None = None,
	healthy: bool | None = None,
	cut_by: str | None = None,
	buffer: contract.Buffer | None = None,
) -> DisplayedSound:
	"""Un sonore, et ce qui dépend de sa place : à l'antenne, ou à venir."""
	lender_id, lender = reference(sound, "lender")
	sequence_id, sequence = reference(sound, "sequence")
	bank_id, bank = reference(sound, "bank")
	level, target = None, None
	if buffer is not None:
		level, target = buffer.level_seconds, buffer.target_seconds
	return DisplayedSound(
		sound=sound.id,
		stream=word(contract.SoundType, sound.type) == "stream",
		artist=given(sound, "artist"),
		title=given(sound, "title"),
		event=sound.event.name,
		location=given(sound, "location"),
		start=start,
		duration=given(sound, "duration_seconds"),
		estimated_end=estimated_end,
		progress=progress,
		healthy=healthy,
		position=position,
		id_event=sound.event.id,
		priority_event=word(contract.Priority, sound.event.priority),
		start_event=wall(given(sound.event, "wall_start")),
		end_event=wall(given(sound.event, "wall_end")),
		sequence=sequence,
		sequence_id=sequence_id,
		bank=bank,
		id_bank=bank_id,
		public_text=given(sound, "public_text"),
		cut_by=cut_by,
		lender=lender,
		lender_id=lender_id,
		buffer_level=level,
		buffer_target=target,
	)


def _playing(playing: contract.PlayingSound | None) -> DisplayedSound | None:
	if playing is None:
		return None
	return _sound(
		playing.sound,
		start=local(playing.start),
		estimated_end=local(given(playing, "estimated_end")),
		progress=given(playing, "progress"),
		position=playing.position_seconds,
		cut_by=reference(playing, "cut_by")[1],
		buffer=given(playing, "buffer"),
	)


def _planned(planned: contract.PlannedSound) -> DisplayedSound:
	return _sound(
		planned.sound,
		start=local(given(planned, "estimated_start")),
		estimated_end=local(given(planned, "estimated_end")),
		healthy=given(planned, "healthy"),
	)


def _following_event(event: contract.Occurrence | None) -> FollowingEvent | None:
	if event is None:
		return None
	start = wall(given(event, "wall_start"))
	if start is None:
		raise ValueError(_("a next event has a start"))
	return FollowingEvent(
		id=event.id,
		name=event.name,
		priority=word(contract.Priority, event.priority),
		start=start,
		end=wall(given(event, "wall_end")),
	)


def read_state(state: contract.State) -> PlaybackState:
	"""L'état que dit un message du contrat ; ValueError s'il est incomplet."""
	following = None
	if state.HasField("next"):
		following = _planned(state.next)
	return PlaybackState(
		word(contract.Status, state.status),
		_playing(given(state, "current")),
		following,
		tuple(_planned(planned) for planned in state.upcoming),
		_following_event(given(state, "next_event")),
		outgoing=_playing(given(state, "outgoing")),
	)


class StateClient(QObject):
	"""Client de la socket d'état, dans la boucle d'événements de Qt : aucun fil, aucune attente."""

	received_state = Signal(object)
	"""Chaque EtatLecture reçu, et ARRET quand la socket manque ou se ferme."""

	def __init__(self, path: Path, parent: QObject | None = None) -> None:
		super().__init__(parent)
		self.path = path
		self._frames = Frames(LONGEST_PUBLICATION)
		self._socket = QLocalSocket(self)
		self._socket.readyRead.connect(self._read)
		self._socket.disconnected.connect(self._lost)
		self._socket.errorOccurred.connect(self._lost)
		self._restarted = QTimer(self)
		self._restarted.setSingleShot(True)
		self._restarted.setInterval(RESTARTED)
		self._restarted.timeout.connect(self.open_connection)

	def open_connection(self) -> None:
		self._frames = Frames(LONGEST_PUBLICATION)
		self._socket.abort()
		self._socket.connectToServer(str(self.path))

	def player_pid(self) -> int | None:
		"""Le processus du Machin player qui répond sur la socket, lu par SO_PEERCRED ; None sans connexion."""
		if self._socket.state() != QLocalSocket.LocalSocketState.ConnectedState:
			return None
		# fromfd travaille sur une copie du descripteur : la fermer laisse la connexion de Qt ouverte.
		with socket.fromfd(int(self._socket.socketDescriptor()), socket.AF_UNIX, socket.SOCK_STREAM) as copies:
			identity = copies.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i"))
		pid, _uid, _gid = struct.unpack("3i", identity)
		return int(pid)

	def send(self, request: contract.Request) -> bool:
		"""Envoie une demande au binaire lecture ; False sans connexion."""
		if self._socket.state() != QLocalSocket.LocalSocketState.ConnectedState:
			return False
		self._socket.write(framed(request))
		self._socket.flush()
		return True

	def shut_down(self) -> None:
		self._restarted.stop()
		self._socket.abort()

	def _lost(self, *_: object) -> None:
		self.received_state.emit(STOP)
		if not self._restarted.isActive():
			self._restarted.start()

	def _read(self) -> None:
		try:
			for frame in self._frames.feed(bytes(self._socket.readAll().data())):
				self._receive(frame)
		except TooLong as error:
			# Ce qui suit n'a plus de sens : l'interface se reconnecte
			# (https://github.com/dascritch/machincast/issues/187).
			log.warning(_("state socket {path}: {error}").format(path=self.path, error=error))
			self._socket.abort()

	def _receive(self, frame: bytes) -> None:
		try:
			state = read_state(contract.Publication.FromString(frame).state)
		except (DecodeError, ValueError) as error:
			log.warning(
				_("state socket {path}: unreadable message ignored: {error}").format(path=self.path, error=error)
			)
			return
		self.received_state.emit(state)
