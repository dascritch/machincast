"""Lire ce que publie Machin player (https://github.com/dascritch/machincast/issues/1090), de la même façon dans
l'interface, le serveur intranet et les plugins.
"""

import socket
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

from google.protobuf.message import DecodeError, Message
from google.protobuf.timestamp_pb2 import Timestamp

from machincast.i18n import _
from machincast.shared.protocol import player_pb2 as contract
from machincast.shared.protocol.framing import Frames, TooLong

if TYPE_CHECKING:
	from google.protobuf.internal.enum_type_wrapper import EnumTypeWrapper

LONGEST_PUBLICATION = 1024 * 1024
"""Octets d'une publication, au plus : un état, même avec de longs chemins, en fait bien moins."""


def last_state(path: Path, timeout: float) -> contract.State | None:
	"""Le dernier état que publie Machin player sur cette socket ; None s'il ne diffuse pas, ou n'a rien dit de lisible à
	temps."""
	frames = Frames(LONGEST_PUBLICATION)
	try:
		with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
			client.settimeout(timeout)
			client.connect(str(path))
			while (chunk := client.recv(65536)) != b"":
				for frame in frames.feed(chunk):
					publication = contract.Publication.FromString(frame)
					if publication.HasField("state"):
						return publication.state
	except (OSError, DecodeError, TooLong):
		return None
	return None


def word(names: "EnumTypeWrapper", value: int) -> str:
	"""Une valeur du contrat, telle que MachinCast l'écrit partout ailleurs : « dead_air » pour STATUS_DEAD_AIR ;
	ValueError si elle n'est pas précisée, ou inconnue."""
	if value == 0:
		raise ValueError(_("a value of the state is missing"))
	prefix = names.Name(0).removesuffix("UNSPECIFIED")
	return names.Name(value).removeprefix(prefix).lower()


def given(message: Message, name: str) -> Any:
	"""La valeur d'un champ facultatif, ou None s'il est absent ; ValueError si le contrat n'a pas ce champ."""
	if not message.HasField(name):
		return None
	return getattr(message, name)


def reference(message: Message, name: str) -> tuple[int | None, str | None]:
	"""L'identifiant et le nom de ce que nomme un champ facultatif, une Reference ; deux None s'il est absent."""
	found = given(message, name)
	if found is None:
		return None, None
	return found.id, given(found, "name")


def local(instant: Timestamp | None) -> datetime | None:
	"""Un instant du contrat, à l'heure du poste."""
	if instant is None:
		return None
	return instant.ToDatetime(UTC).astimezone()


def wall(text: str | None) -> datetime | None:
	"""Une heure murale du contrat, sans fuseau."""
	if text is None:
		return None
	return datetime.fromisoformat(text)
