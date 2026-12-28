"""Les messages du contrat sur une socket (https://github.com/dascritch/machincast/issues/1089) : chacun est précédé de sa
longueur, le cadrage standard de protobuf (google.protobuf.proto.serialize_length_prefixed).

Une socket rend des octets sans égard aux messages : la moitié d'un, ou trois à la fois. Frames les redécoupe.
"""

import io
import socket
from collections.abc import Iterator

from google.protobuf import proto
from google.protobuf.message import Message

from machincast.i18n import _

LENGTH_BYTES = 5
"""Octets d'une longueur, au plus : de quoi écrire 32 bits, 7 par octet."""


class TooLong(Exception):
	"""Un message plus long que permis, ou une longueur illisible. La suite des octets n'a plus de sens : celui qui les
	reçoit ferme la connexion."""


def framed(message: Message) -> bytes:
	"""Le message, précédé de sa longueur, prêt à envoyer."""
	output = io.BytesIO()
	proto.serialize_length_prefixed(message, output)
	return output.getvalue()


def received(client: socket.socket, longest: int) -> Iterator[bytes]:
	"""Les messages, encore encodés, que reçoit cette socket, jusqu'à ce que l'autre bout la ferme."""
	frames = Frames(longest)
	while (chunk := client.recv(65536)) != b"":
		yield from frames.feed(chunk)


class Frames:
	"""Les messages, encore encodés, d'une suite d'octets reçue par morceaux."""

	def __init__(self, longest: int) -> None:
		self.longest = longest
		"""Octets d'un message, au plus : ce qui attend sa suite ne grossit pas au-delà."""
		self._buffer = b""

	def feed(self, received: bytes) -> Iterator[bytes]:
		"""Les messages que ces octets complètent, dans l'ordre ; lève TooLong après ceux qui précèdent un message trop
		long."""
		self._buffer += received
		while (header := self._header()) is not None:
			start, length = header
			if length > self.longest:
				raise TooLong(_("a message of more than {longest} bytes").format(longest=self.longest))
			if len(self._buffer) < start + length:
				return
			frame = self._buffer[start : start + length]
			self._buffer = self._buffer[start + length :]
			yield frame

	def _header(self) -> tuple[int, int] | None:
		"""Où commence le prochain message, et sa longueur ; None s'il manque des octets pour la lire. Chaque octet en donne
		7 bits, les plus faibles d'abord, et son bit fort dit qu'un autre suit."""
		length = 0
		for position, byte in enumerate(self._buffer[:LENGTH_BYTES]):
			length |= (byte & 0x7F) << (7 * position)
			if byte < 0x80:
				return position + 1, length
		if len(self._buffer) >= LENGTH_BYTES:
			raise TooLong(_("a message whose length cannot be read"))
		return None
