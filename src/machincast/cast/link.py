"""Le lien de Machin cast avec Machin player : sa socket d'état, lue sans fin
(https://github.com/dascritch/machincast/issues/1120)."""

import contextlib
import hashlib
import logging
import socket
import threading
from collections.abc import Iterator
from pathlib import Path

from google.protobuf.message import DecodeError

from machincast.i18n import _
from machincast.shared.protocol import player_pb2 as contract
from machincast.shared.protocol.framing import Frames, TooLong
from machincast.shared.protocol.reading import LONGEST_PUBLICATION

RETRY = 1.0
"""Secondes entre deux essais de joindre Machin player."""
PAUSE = 0.5
"""Secondes sans rien recevoir avant de regarder s'il faut s'arrêter."""

log = logging.getLogger(__name__)


def _name(path: Path) -> str:
	"""L'octet nul en fait l'adresse d'une socket abstraite de Linux : aucun fichier, et le noyau la rend dès que le
	programme s'arrête, même tué."""
	return f"\0machincast-cast-{hashlib.sha256(str(path.resolve()).encode()).hexdigest()}"


def claim(path: Path) -> socket.socket | None:
	"""La place de Machin cast sur cette antenne, à garder ouverte ; None si un autre l'a."""
	place = socket.socket(socket.AF_UNIX)
	try:
		place.bind(_name(path))
	except OSError:
		place.close()
		return None
	return place


def busy(path: Path) -> bool:
	"""Un Machin cast suit-il cette antenne ?"""
	place = claim(path)
	if place is None:
		return True
	place.close()
	return False


def states(path: Path, stopping: threading.Event) -> Iterator[contract.State | None]:
	"""Chaque état publié, et None à chaque essai qui ne trouve pas Machin player, jusqu'à stopping."""
	told = ""
	while not stopping.is_set():
		try:
			yield from _connection(path, stopping)
			told = ""
		except (FileNotFoundError, ConnectionRefusedError):
			# Machin player n'est pas lancé : rien à en dire.
			told = ""
		except (OSError, DecodeError, TooLong) as error:
			if str(error) != told:
				told = str(error)
				log.warning(_("the state of Machin player cannot be read: {error}").format(error=error))
		yield None
		stopping.wait(RETRY)


def _connection(path: Path, stopping: threading.Event) -> Iterator[contract.State]:
	"""Les états d'une connexion, jusqu'à ce que Machin player la ferme."""
	frames = Frames(LONGEST_PUBLICATION)
	with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
		client.settimeout(PAUSE)
		client.connect(str(path))
		while not stopping.is_set():
			with contextlib.suppress(TimeoutError):
				received = client.recv(65536)
				if received == b"":
					return
				for frame in frames.feed(received):
					publication = contract.Publication.FromString(frame)
					if publication.HasField("state"):
						yield publication.state
