"""Socket d'état du binaire lecture (https://github.com/dascritch/machincast/issues/20, spec § 5.4 et § 4.6).

Le binaire publie son état sur une socket Unix, lue par l'interface. À chaque client qui se connecte, il envoie le
dernier état, puis chaque nouvel état : un message Publication du contrat protobuf,
machincast/shared/protocol/player.proto, qui en décrit chaque champ, précédé de sa longueur
(https://github.com/dascritch/machincast/issues/1090). La diffusion publie à chaque changement, et au moins toutes les
MINIMAL_PUBLICATION secondes pour la progression.

La socket est réservée au compte qui diffuse : son répertoire est en 0700, la socket en 0600 ; avec le service,
au groupe du service, 0660, dans son répertoire d'exécution. Une seconde socket, au même protocole, est réservée au
serveur intranet, dont chaque demande nomme le compte de l'API qui la fait
(https://github.com/dascritch/machincast/issues/549). Une socket déjà
ouverte par un autre Machin player refuse la seconde diffusion (BusyStateSocket) ; une socket laissée par un
binaire arrêté brutalement est remplacée.

Chaque client a son fil : un client lent ou qui se déconnecte ne bloque jamais la diffusion.

Dans l'autre sens, un client peut envoyer des demandes (https://github.com/dascritch/machincast/issues/104) : des
messages Request du même contrat, qui les décrit une à une, chacun précédé de sa longueur (https://github.com/dascritch/machincast/issues/1089). Un fil par client les lit, vérifie ce que
protobuf ne vérifie pas (read_request), et les garde jusqu'au pas suivant de la diffusion (requests). Une demande
illisible ou incomplète est ignorée, et signalée dans le journal du binaire ; une demande plus longue que MAXIMAL_SIZE
ferme la connexion : la suite des octets n'a plus de sens. Une demande de l'intranet peut donner un identifiant : le
binaire lui répond, sur la même connexion, entre deux états, faite ou refusée avec sa raison (Request.respond,
https://github.com/dascritch/machincast/issues/593). Seul le compte qui diffuse peut ouvrir la socket : il n'y a rien
d'autre à vérifier.
"""

import contextlib
import dataclasses
import functools
import logging
import os
import queue
import re
import socket
import stat
import threading
from _thread import LockType
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

from google.protobuf.message import DecodeError

from machincast import service
from machincast.i18n import _
from machincast.protection import check_writing
from machincast.shared.protocol import player_pb2 as contract
from machincast.shared.protocol.framing import Frames, TooLong, framed

if TYPE_CHECKING:
	from machincast.player.sound_repository import SoundHealth

log = logging.getLogger(__name__)

MINIMAL_PUBLICATION = 1.0
"""Intervalle maximal entre deux messages, en secondes, pour suivre la progression."""
CLIENTS_WAITING = 1.0
"""Délai laissé aux clients pour recevoir le dernier message, à la fermeture."""
INTERRUPT = "interrupt"
REREAD_GRID = "reread_grid"
REGENERATE = "regenerate"
"""Refaire le prochain sonore et les sonores à venir (https://github.com/dascritch/machincast/issues/858)."""
ADVANCE = "advance"
"""Avancer l'événement suivant, nommé par son identifiant (https://github.com/dascritch/machincast/issues/257)."""
CUT_BY_FALLBACK = "cut_by_fallback"
CUT_BY_FEED = "cut_by_feed"
INSERT = "insert"
"""Jouer après le sonore en cours une séquence, ou un sonore d'une banque (https://github.com/dascritch/machincast/issues/530)."""
INSERTION_BLANKS: dict[contract.InsertionBlank, str | None] = {
	contract.INSERTION_BLANK_UNSPECIFIED: None,
	contract.INSERTION_BLANK_BEFORE: "before",
	contract.INSERTION_BLANK_AFTER: "after",
	contract.INSERTION_BLANK_BOTH: "both",
}
"""Où une insertion demande un blanc (https://github.com/dascritch/machincast/issues/594) : avant ce qui est inséré,
après, ou les deux."""
INTERRUPTIONS: dict[contract.Interruption, str] = {
	contract.INTERRUPTION_SOUND: "sound",
	contract.INTERRUPTION_SEQUENCE: "sequence",
	contract.INTERRUPTION_EVENT: "event",
	contract.INTERRUPTION_RESTART_SOUND: "restart_sound",
	contract.INTERRUPTION_RESTART_EVENT: "restart_event",
	contract.INTERRUPTION_RESTART_SEQUENCE: "restart_sequence",
}
"""Ce qu'une demande peut interrompre (https://github.com/dascritch/machincast/issues/104) ; revenir au début du sonore
ou de l'événement à l'antenne (https://github.com/dascritch/machincast/issues/366)."""
MAXIMAL_SIZE = 4096
"""Octets d'une demande, au plus : au-delà, la connexion est fermée."""
INTERFACE = "interface"
INTRANET = "intranet"
"""D'où vient une demande : de la socket d'état, que lisent l'interface et le compte de MachinCast, ou de celle de
l'intranet, que seul le serveur intranet joint (https://github.com/dascritch/machincast/issues/549)."""
USER_NAME = re.compile(r"^[A-Za-z0-9._-]{1,255}$")
"""Un nom de compte de l'API, comme api_users.name l'accepte."""
REQUEST_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
IGNORED_REQUEST = _("request ignored on the state socket")


@dataclass(frozen=True)
class Request:
	"""Une demande d'un client de la socket d'état : interrompre un élément de l'antenne, ou relire la grille."""

	item: str = ""
	"""Pour une interruption : « sonore », « sequence » ou « evenement »."""
	command: str = INTERRUPT
	event: int | None = None
	"""Pour une avance : l'identifiant de l'événement suivant attendu ; pour une coupure par le secours, celui du
	secours."""
	feed: int | None = None
	"""Pour une coupure par un feed : son identifiant."""
	sequence: int | None = None
	bank: int | None = None
	"""Pour une insertion : la séquence, ou la banque, à jouer après le sonore en cours."""
	sound: int | None = None
	"""Pour une insertion : le sonore à jouer après le sonore en cours
	(https://github.com/dascritch/machincast/issues/675)."""
	blank: str | None = None
	"""Pour une insertion : où elle demande un blanc, parmi INSERTION_BLANKS ; None, sans blanc."""
	origin: str = INTERFACE
	"""La socket qui l'a reçue : INTERFACE ou INTRANET (https://github.com/dascritch/machincast/issues/549)."""
	user: str | None = None
	"""Le compte de l'API qui la fait, pour une demande de l'intranet : le serveur intranet le tient de la session."""
	reply: str | None = None
	"""L'identifiant que donne une demande de l'intranet, pour recevoir sa réponse."""
	answer: Callable[[contract.Reply], None] | None = field(default=None, compare=False, repr=False)
	"""Envoie une réponse au client qui a fait la demande, entre deux états publiés."""

	def respond(self, refusal: str | None) -> None:
		"""Répond à une demande qui a un identifiant : faite, ou refusée avec sa raison, en anglais, que le client
		traduit (https://github.com/dascritch/machincast/issues/593) ; rien sans identifiant."""
		if (self.reply is None) or (self.answer is None):
			return
		self.answer(contract.Reply(request_id=self.reply, done=refusal is None, reason=refusal))


def read_request(message: contract.Request, origin: str = INTERFACE) -> Request:
	"""La demande que dit un message reçu de la socket d'origin ; ValueError si elle est incomplète ou inconnue. protobuf a
	vérifié les types ; un champ oublié, lui, se lit comme zéro ou vide."""
	user = _user(message, origin)
	reply = _reply(message, origin)
	return dataclasses.replace(_command(message), origin=origin, user=user, reply=reply)


def _user(message: contract.Request, origin: str) -> str | None:
	"""Le compte de l'API d'une demande : obligatoire de l'intranet, refusé d'ailleurs, où rien ne dit qui l'a écrit."""
	if origin != INTRANET:
		if message.HasField("user"):
			raise ValueError(_("the user of a request is given only on the socket of the intranet"))
		return None
	if USER_NAME.fullmatch(message.user) is None:
		raise ValueError(_("a request of the intranet names the user who makes it"))
	return message.user


def _reply(message: contract.Request, origin: str) -> str | None:
	"""L'identifiant d'une demande : facultatif, et seulement de l'intranet."""
	if not message.HasField("id"):
		return None
	if origin != INTRANET:
		raise ValueError(_("the identifier of a request is given only on the socket of the intranet"))
	if REQUEST_ID.fullmatch(message.id) is None:
		raise ValueError(_("the identifier of a request: 1 to 64 letters, digits, “_” or “-”"))
	return message.id


def _command(message: contract.Request) -> Request:
	"""La demande que dit le message, sans son origine."""
	match message.WhichOneof("command"):
		case "interrupt":
			item = INTERRUPTIONS.get(message.interrupt.item)
			if item is None:
				raise ValueError(_("nothing of that kind to interrupt: {item}").format(item=message.interrupt.item))
			return Request(item)
		case "insert":
			return _insertion(message.insert)
		case "advance":
			return Request(command=ADVANCE, event=_identifier(message.advance.event_id))
		case "cut_by_fallback":
			return Request(command=CUT_BY_FALLBACK, event=_identifier(message.cut_by_fallback.event_id))
		case "cut_by_feed":
			return Request(command=CUT_BY_FEED, feed=_identifier(message.cut_by_feed.feed_id))
		case "reread_grid":
			return Request(command=REREAD_GRID)
		case "regenerate":
			return Request(command=REGENERATE)
		case _:
			raise ValueError(_("the request does not say what to do"))


def _identifier(value: int) -> int:
	"""L'identifiant que donne la demande ; ValueError s'il manque, protobuf le lisant alors comme zéro."""
	if value <= 0:
		raise ValueError(_("the identifier of what the request aims at is missing"))
	return value


def _insertion(insert: contract.Insert) -> Request:
	"""Une demande d'insertion : sa séquence, sa banque ou son sonore, et le blanc qu'elle demande, s'il y en a un."""
	if insert.blank not in INSERTION_BLANKS:
		raise ValueError(_("the blank of an insertion is before, after or both"))
	request = Request(command=INSERT, blank=INSERTION_BLANKS[insert.blank])
	match insert.WhichOneof("target"):
		case "sequence_id":
			return dataclasses.replace(request, sequence=_identifier(insert.sequence_id))
		case "bank_id":
			return dataclasses.replace(request, bank=_identifier(insert.bank_id))
		case _:
			return dataclasses.replace(request, sound=_identifier(insert.sound_id))


class BusyStateSocket(Exception):
	"""Un autre Machin player diffuse déjà sur cette socket."""


HEALTHY_STATES = ("active", "scheduled")
"""Un sonore encore programmé peut être annoncé avant sa date de début : il passera à partir d'elle
(https://github.com/dascritch/machincast/issues/962)."""


def is_healthy(record: "SoundHealth | None") -> bool | None:
	"""Indicateur « sain » (spec § 4.6) : fichier présent, actif ou programmé, lisible, dernière lecture sans incident.

	L'état vient du dépôt des sons (SoundRepository.health). None pour un stream, qui n'est pas testé automatiquement.
	"""
	if record is None:
		return False
	if record.sound_type == "stream":
		return None
	if (record.state not in HEALTHY_STATES) or (record.location is None) or (record.last is False):
		return False
	path = Path(record.location)
	return (path.is_file()) and (os.access(path, os.R_OK))


def instant(value: datetime | None) -> str | None:
	if value is None:
		return None
	return value.isoformat()


class StateSocket:
	"""Serveur de la socket d'état : un fil pour accepter les clients, un fil par client. Avec intranet, une seconde
	socket au même protocole, pour le seul serveur intranet, dont chaque demande nomme le compte de l'API qui la fait
	(https://github.com/dascritch/machincast/issues/549) ; les clients des deux reçoivent les mêmes états."""

	def __init__(self, path: Path, intranet: Path | None = None) -> None:
		self.path = path
		self.intranet = intranet
		self._servers: list[tuple[socket.socket, Path]] = []
		self._condition = threading.Condition()
		self._message = b""
		self._number = 0
		self._closed = False
		self._sent_list: dict[int, int] = {}
		"""Dernier message envoyé à chaque client, par identifiant de fil."""
		self._feeds: list[threading.Thread] = []
		self._requests: queue.SimpleQueue[Request] = queue.SimpleQueue()
		self._replies: dict[tuple[str, str], contract.Reply] = {}
		"""La réponse déjà donnée à une demande de l'intranet, par compte et identifiant
		(https://github.com/dascritch/machincast/issues/1174) : une demande renvoyée avec les mêmes (user, id)
		reçoit la même réponse, sans rejouer la commande."""
		self._waiting: dict[tuple[str, str], list[Callable[[contract.Reply], None]]] = {}
		"""Les clients qui attendent la réponse d'une demande en cours, par compte et identifiant."""
		self._replies_lock = threading.Lock()

	def requests(self) -> list[Request]:
		"""Les demandes reçues depuis le dernier appel, dans l'ordre d'arrivée."""
		received_list = []
		while True:
			try:
				received_list.append(self._requests.get_nowait())
			except queue.Empty:
				return received_list

	def open_(self) -> None:
		"""Crée la socket, et celle de l'intranet ; lève BusyStateSocket si un autre Machin player l'a déjà ouverte."""
		paths = [(self.path, INTERFACE)]
		if self.intranet is not None:
			paths.append((self.intranet, INTRANET))
		try:
			for path, origin in paths:
				server = self._bind(path)
				self._servers.append((server, path))
				feed = threading.Thread(
					target=self._accept, args=(server, origin), name=f"{origin} socket", daemon=True
				)
				self._feeds.append(feed)
				feed.start()
		except BaseException:
			self._close_servers()
			raise

	def _bind(self, path: Path) -> socket.socket:
		"""Une socket qui écoute à ce chemin, à son mode : celui du groupe dans un répertoire partagé, privée ailleurs."""
		check_writing(path)
		directory = path.parent
		# Dans le répertoire du service, la socket est à son groupe : le compte de MachinCast la lit et y écrit ; le
		# répertoire est à tmpfiles.d (https://github.com/dascritch/machincast/issues/381). De même dans celui du
		# serveur intranet, à son groupe (https://github.com/dascritch/machincast/issues/549). Ailleurs, privée.
		shared = directory in (service.runtime(), service.intranet_runtime())
		mode = 0o600
		if shared:
			mode = 0o660
		else:
			directory.mkdir(mode=0o700, parents=True, exist_ok=True)
			os.chmod(directory, 0o700)
		if (path.exists()) or (path.is_symlink()):
			if self._busy(path):
				raise BusyStateSocket(_("{path}: another Machin player is already broadcasting").format(path=path))
			if not stat.S_ISSOCK(path.lstat().st_mode):
				raise OSError(_("{path} exists and is not a socket").format(path=path))
			path.unlink()  # fichier de MachinCast : socket d'état laissée par un arrêt brutal
		server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
		try:
			old = os.umask(0o777 & ~mode)
			try:
				server.bind(str(path))
			finally:
				os.umask(old)
			os.chmod(path, mode)
			server.listen()
			server.settimeout(0.2)
		except BaseException:
			# Une socket qui n'écoute pas ne reste pas ouverte (https://github.com/dascritch/machincast/issues/187).
			server.close()
			raise
		return server

	def _busy(self, path: Path) -> bool:
		with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as trial:
			try:
				trial.connect(str(path))
			except OSError:
				return False
		return True

	def publish(self, state: contract.State) -> None:
		"""Envoie l'état à tous les clients, et à ceux qui se connecteront ensuite."""
		message = framed(contract.Publication(state=state))
		with self._condition:
			self._message = message
			self._number += 1
			self._condition.notify_all()

	def shut_down(self) -> None:
		"""Laisse aux clients le temps de recevoir le dernier message, puis ferme et efface les sockets."""
		if self._servers == []:
			return
		with self._condition:
			self._condition.wait_for(self._all_sent, CLIENTS_WAITING)
			self._closed = True
			self._condition.notify_all()
		for feed in self._feeds:
			feed.join(CLIENTS_WAITING)
		self._close_servers()

	def _close_servers(self) -> None:
		for server, path in self._servers:
			server.close()
			path.unlink(missing_ok=True)  # fichier de MachinCast : socket d'état
		self._servers = []
		self._feeds = []

	def _accept(self, server: socket.socket, origin: str) -> None:
		while not self._closed:
			try:
				client, _ = server.accept()
			except TimeoutError:
				# Le délai d'attente laisse voir la fermeture de la socket.
				pass
			except OSError:
				return
			else:
				threading.Thread(target=self._serve, args=(client, origin), name="state client", daemon=True).start()

	def _all_sent(self) -> bool:
		"""Chaque client a reçu le dernier message."""
		return all(sent >= self._number for sent in self._sent_list.values())

	def _to_send(self, sent: int) -> bool:
		return (self._number > sent) or (self._closed)

	def _serve(self, client: socket.socket, origin: str = INTERFACE) -> None:
		key = threading.get_ident()
		sent = 0
		# Une réponse ne s'écrit pas au milieu d'un état : chacun prend le verrou du client.
		writing = threading.Lock()
		with client:
			client.settimeout(CLIENTS_WAITING)
			threading.Thread(
				target=self._listen, args=(client, origin, writing), name="client requests", daemon=True
			).start()
			while True:
				message = None
				with self._condition:
					self._sent_list[key] = sent
					self._condition.notify_all()
					self._condition.wait_for(functools.partial(self._to_send, sent), 0.5)
					if self._number > sent:
						message, sent = self._message, self._number
					else:
						if self._closed:
							break
				if message is not None:
					try:
						with writing:
							client.sendall(message)
					except OSError:
						break
			with self._condition:
				self._sent_list.pop(key, None)
				self._condition.notify_all()

	def _listen(self, client: socket.socket, origin: str = INTERFACE, writing: LockType | None = None) -> None:
		"""Les demandes du client, jusqu'à sa déconnexion ou la fermeture de la socket."""
		answer = functools.partial(_answer, client, (writing) or (threading.Lock()))
		frames = Frames(MAXIMAL_SIZE)
		while not self._closed:
			try:
				received = client.recv(MAXIMAL_SIZE)
				if received == b"":
					return
				for frame in frames.feed(received):
					self._receive(frame, origin, answer)
			except TimeoutError:
				# Le délai d'attente laisse voir la fermeture de la socket.
				pass
			except TooLong as error:
				log.warning(_("{ignored_request}: {error}").format(ignored_request=IGNORED_REQUEST, error=error))
				_hang_up(client)
				return
			except OSError:
				return

	def _receive(self, frame: bytes, origin: str, answer: Callable[[contract.Reply], None]) -> None:
		"""Une demande reçue attend le pas suivant de la diffusion ; illisible ou incomplète, elle est ignorée. Une
		demande de l'intranet déjà reçue avec le même (user, id) reçoit sa réponse d'origine sans être rejouée."""
		message = contract.Request()
		try:
			message.ParseFromString(frame)
			received = read_request(message, origin)
		except (DecodeError, ValueError) as error:
			log.warning(_("{ignored_request}: {error}").format(ignored_request=IGNORED_REQUEST, error=error))
			if (origin == INTRANET) and (REQUEST_ID.fullmatch(message.id) is not None):
				answer(contract.Reply(request_id=message.id, done=False, reason=str(error)))
			return
		key = _request_key(received)
		if key is None:
			self._requests.put(dataclasses.replace(received, answer=answer))
			return
		with self._replies_lock:
			previous = self._replies.get(key)
			if previous is None:
				listeners = self._waiting.setdefault(key, [])
				listeners.append(answer)
				first = len(listeners) == 1
		if previous is not None:
			self._audit(key, received, previous)
			answer(previous)
			return
		if not first:
			return

		def settle(reply: contract.Reply) -> None:
			with self._replies_lock:
				self._replies[key] = reply
				waiting = self._waiting.pop(key, [])
			self._audit(key, received, reply)
			for waiting_answer in waiting:
				waiting_answer(reply)

		self._requests.put(dataclasses.replace(received, answer=settle))

	def _audit(self, key: tuple[str, str], request: Request, reply: contract.Reply) -> None:
		"""Une ligne d'audit d'une demande identifiée : le compte, l'identifiant, la commande et l'issue, sans donnée
		sensible (https://github.com/dascritch/machincast/issues/1174)."""
		outcome = "done"
		if not reply.done:
			outcome = "refused"
		log.info(
			_(
				"request to Machin player from “{user}”, identifier “{identifier}”, command “{command}”: {outcome}"
			).format(
				user=key[0],
				identifier=key[1],
				command=request.command,
				outcome=outcome,
			)
		)


def _request_key(request: Request) -> tuple[str, str] | None:
	"""La clé de déduplication d'une demande de l'intranet : son compte et son identifiant ; None sinon."""
	if (request.user is None) or (request.reply is None):
		return None
	return request.user, request.reply


def _hang_up(client: socket.socket) -> None:
	"""Ferme la connexion des deux côtés : le fil qui publie les états s'arrête à son prochain envoi."""
	with contextlib.suppress(OSError):
		client.shutdown(socket.SHUT_RDWR)


def _answer(client: socket.socket, writing: threading.Lock, reply: contract.Reply) -> None:
	"""Une réponse au client, entre deux états ; un client parti ne reçoit rien."""
	try:
		with writing:
			client.sendall(framed(contract.Publication(reply=reply)))
	except OSError:
		return
