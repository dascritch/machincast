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


def address(path: Path) -> str:
	"""La place de Machin cast sur cette antenne : un seul peut la prendre. L'octet nul en fait l'adresse d'une socket abstraite de Linux : aucun fichier, et le noyau la rend dès que le
	programme s'arrête, même tué."""
	return f"\0machincast-cast-{hashlib.sha256(str(path.resolve()).encode()).hexdigest()}"


def states(path: Path, stopping: threading.Event) -> Iterator[contract.State | None]:
	"""Chaque état publié, et None à chaque essai qui ne trouve pas Machin player, jusqu'à stopping. Une raison de ne pas
	lire son état se dit une fois au journal ; Machin player arrêté n'en est pas une."""
	told = ""
	while not stopping.is_set():
		reason = ""
		try:
			with contextlib.suppress(FileNotFoundError, ConnectionRefusedError):
				yield from _connection(path, stopping)
		except (OSError, DecodeError, TooLong) as error:
			reason = str(error)
		if reason not in ("", told):
			log.warning(_("the state of Machin player cannot be read: {error}").format(error=reason))
		told = reason
		yield None
		stopping.wait(RETRY)


def _connection(path: Path, stopping: threading.Event) -> Iterator[contract.State]:
	"""Les états d'une connexion, jusqu'à ce que Machin player la ferme : à qui ne demande rien, il ne publie qu'eux."""
	frames = Frames(LONGEST_PUBLICATION)
	received = None
	with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
		client.settimeout(PAUSE)
		client.connect(str(path))
		while (received != b"") and (not stopping.is_set()):
			with contextlib.suppress(TimeoutError):
				received = client.recv(65536)
				for frame in frames.feed(received):
					yield contract.Publication.FromString(frame).state
