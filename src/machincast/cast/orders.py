"""Les ordres que Machin cast reçoit de l'interface (https://github.com/dascritch/machincast/issues/1153), sur une socket à lui,
à côté de la socket d'état : cast.sock.

Un ordre nomme le plugin qui le suit, par le point « cast.order ». Chacun a son fil : un envoi qui attend une destination
muette ne retient ni l'antenne, ni un autre ordre. La socket est réservée au compte qui diffuse ; avec le service, à son
groupe, comme la socket d'état.
"""

import contextlib
import json
import logging
import socket
import threading
from collections.abc import Iterator
from pathlib import Path

from google.protobuf.message import DecodeError

from machincast import service
from machincast.i18n import _
from machincast.plugins.points import Points
from machincast.shared import cast_orders
from machincast.shared.protocol import cast_pb2 as contract
from machincast.shared.protocol.framing import TooLong, framed

POINT = "cast.order"
RECEIVING = 5.0
"""Secondes laissées à un client pour envoyer son ordre, et recevoir la réponse."""

log = logging.getLogger(__name__)


@contextlib.contextmanager
def desk(state_socket: Path, points: Points) -> Iterator[None]:
	"""Reçoit les ordres tant que dure le bloc. Une socket qui ne s'ouvre pas se dit au journal : les envois continuent
	sans elle. Machin cast est seul sur son antenne : une socket déjà là vient d'un arrêt brutal."""
	path = cast_orders.address(state_socket)
	with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as server:
		try:
			_open(server, path)
		except OSError as error:
			log.error(_("the orders of the interface cannot be received: {error}").format(error=error))
			yield
			return
		threading.Thread(target=_accept, args=(server, points), name="orders", daemon=True).start()
		try:
			yield
		finally:
			with contextlib.suppress(OSError):
				server.shutdown(socket.SHUT_RDWR)
			path.unlink(missing_ok=True)  # fichier de MachinCast : socket des ordres de Machin cast


def _open(server: socket.socket, path: Path) -> None:
	"""La socket écoute à ce chemin : au groupe dans le répertoire du service, privée ailleurs."""
	path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
	if path.is_socket():
		path.unlink()  # fichier de MachinCast : socket des ordres laissée par un arrêt brutal
	server.bind(str(path))
	# Avant listen, personne ne peut s'y connecter.
	path.chmod({service.runtime(): 0o660}.get(path.parent, 0o600))
	server.listen()


def _accept(server: socket.socket, points: Points) -> None:
	"""Un fil par ordre, jusqu'à ce que desk ferme la socket."""
	with contextlib.suppress(OSError):
		while True:
			client, _address = server.accept()
			threading.Thread(target=_serve, args=(client, points), name="order", daemon=True).start()


def _serve(client: socket.socket, points: Points) -> None:
	"""Un ordre, suivi, puis sa réponse ; un client parti ne reçoit rien."""
	with client, contextlib.suppress(OSError):
		client.settimeout(RECEIVING)
		client.sendall(framed(_answer(client, points)))


def _answer(client: socket.socket, points: Points) -> contract.Answer:
	"""La réponse du plugin que nomme l'ordre, ou pourquoi il n'y en a pas."""
	try:
		order = contract.Order.FromString(cast_orders.message(client))
	except (DecodeError, TooLong) as error:
		return contract.Answer(error=_("order that cannot be read: {error}").format(error=error))
	if order.plugin not in points.subscribers(POINT):
		return contract.Answer(
			error=_("the plugin “{plugin}” is not loaded by Machin cast: enable it, then restart the broadcast").format(
				plugin=order.plugin
			)
		)
	answers = points.collect_from(order.plugin, POINT, {"content": order.content})
	if answers == []:
		return contract.Answer(
			error=_("the plugin “{plugin}” failed, the journal of Machin cast says why").format(plugin=order.plugin)
		)
	return contract.Answer(content=json.dumps(answers[0], ensure_ascii=False))
