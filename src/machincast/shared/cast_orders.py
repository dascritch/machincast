"""Commander un plugin de Machin cast (https://github.com/dascritch/machincast/issues/1153) : l'interface demande, Machin cast
fait, sous son compte et avec ses droits, et répond.

Un ordre est un Order du contrat machincast/shared/protocol/cast.proto, la réponse un Answer, chacun précédé de sa
longueur ; l'un et l'autre portent un objet JSON que seul le plugin connaît. Une connexion par ordre.
"""

import json
import socket
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from google.protobuf.message import DecodeError

from machincast.i18n import _
from machincast.shared.protocol import cast_pb2 as contract
from machincast.shared.protocol.framing import TooLong, framed, received

type Ask = Callable[[Mapping[str, Any]], dict[str, Any]]
"""Donne un ordre au plugin de Machin cast, et rend sa réponse ; lève NotDone."""

SOCKET = "cast.sock"
TIMEOUT = 300.0
"""Secondes laissées à un ordre : un envoi à plusieurs destinations qui ne répondent pas attend chacune."""
LONGEST = 16 * 1024 * 1024
"""Octets d'un ordre, ou d'une réponse, au plus."""


class NotDone(Exception):
	"""Un ordre qui n'a pas été suivi, et pourquoi."""


def address(state_socket: Path) -> Path:
	"""La socket des ordres de Machin cast, à côté de la socket d'état de l'antenne qu'il suit."""
	return state_socket.with_name(SOCKET)


def message(client: socket.socket) -> bytes:
	"""Le premier message que reçoit cette socket ; lève ConnectionResetError si elle se ferme avant."""
	for frame in received(client, LONGEST):
		return frame
	raise ConnectionResetError(_("the connection was closed without a message"))


def ask(state_socket: Path, plugin: str, content: Mapping[str, Any], timeout: float = TIMEOUT) -> dict[str, Any]:
	"""Demande au plugin, chargé par Machin cast, de suivre cet ordre, et attend sa réponse ; lève NotDone, avec la
	raison."""
	order = contract.Order(plugin=plugin, content=json.dumps(content, ensure_ascii=False))
	try:
		with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
			client.settimeout(timeout)
			client.connect(str(address(state_socket)))
			client.sendall(framed(order))
			answer = contract.Answer.FromString(message(client))
	except (FileNotFoundError, ConnectionRefusedError) as error:
		raise NotDone(_("Machin cast is not running: start the broadcast")) from error
	except (OSError, DecodeError, TooLong) as error:
		raise NotDone(_("Machin cast does not answer: {error}").format(error=error)) from error
	if answer.HasField("error"):
		raise NotDone(answer.error)
	found: dict[str, Any] = json.loads(answer.content)
	return found
