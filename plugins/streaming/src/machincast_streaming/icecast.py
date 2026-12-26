"""Le client source Icecast (https://github.com/dascritch/machincast/issues/386).

La source s'ouvre comme celle de libshout : une demande HTTP PUT sur le point de montage, avec le compte et le mot de
passe (Basic), le type du flux, son nom public et son débit, et « Expect: 100-continue » ; le relais répond 100 ou 200,
puis reçoit le flux tant que la connexion dure. Tout autre réponse refuse la source (Refused), avec son code et sa
raison : 401 pour un mauvais mot de passe, 403 ou 409 pour un point déjà pris. En https, la connexion est chiffrée et le
certificat du relais vérifié.

En MP3 et en AAC, le titre du flux passe par l'administration du relais, au même compte : GET
/admin/metadata?mount=…&mode=updinfo&song=…&charset=UTF-8. En Ogg, il est dans le flux
(machincast_streaming.encoding). Icecast donne le titre d'un flux MP3 ou AAC aux auditeurs dans le jeu de caractères
de son point de montage, ISO-8859-1 par défaut, et y remplace un caractère absent par une entité HTML : « – » devient
« &#8211; ». Une destination peut translittérer ses titres en ISO-8859-1 (latin1,
https://github.com/dascritch/machincast/issues/813) ; sinon, le point de montage se règle en UTF-8, <charset>.
"""

import base64
import contextlib
import http.client
import re
import socket
import ssl
import unicodedata
from dataclasses import dataclass
from urllib.parse import urlencode, urlsplit

from machincast_streaming.destinations import FORMATS, Destination
from machincast_streaming.texts import t

TIMEOUT = 10.0
"""Secondes laissées au relais pour se joindre, et pour répondre."""
ANSWER_LIMIT = 16384
"""La plus longue réponse du relais à l'ouverture d'une source."""
USER_AGENT = "MachinCast"


LATIN1_REPLACEMENTS = {
	"\u2010": "-",
	"\u2011": "-",
	"\u2012": "-",
	"\u2013": "-",
	"\u2014": "-",
	"\u2015": "-",
	"\u2212": "-",
	"\u2018": "'",
	"\u2019": "'",
	"\u201a": "'",
	"\u201b": "'",
	"\u2032": "'",
	"\u201c": '"',
	"\u201d": '"',
	"\u201e": '"',
	"\u201f": '"',
	"\u2033": '"',
	"\u2039": "<",
	"\u203a": ">",
	"\u2026": "...",
	"\u2022": "\u00b7",
	"\u0152": "OE",
	"\u0153": "oe",
	"\u0141": "L",
	"\u0142": "l",
	"\u0110": "D",
	"\u0111": "d",
	"\u20ac": "EUR",
	"\u2122": "(TM)",
}
"""Ce qui remplace un caractère sans équivalent en ISO-8859-1 par décomposition : tirets, guillemets, points de
suspension, ligatures et lettres barrées."""
LATIN1_UNKNOWN = "?"
"""Un caractère sans aucun équivalent en ISO-8859-1, comme un idéogramme."""


def _latin1_character(character: str) -> str:
	if ord(character) < 256:
		return character
	replacement = LATIN1_REPLACEMENTS.get(character)
	if replacement is not None:
		return replacement
	kept = ""
	# Une lettre accentuée hors d'ISO-8859-1 perd son accent : « ň » devient « n ».
	for part in unicodedata.normalize("NFKD", character):
		if (ord(part) < 256) and (not unicodedata.combining(part)):
			kept += part
	return (kept) or (LATIN1_UNKNOWN)


def latin1(title: str) -> str:
	"""Le titre en caractères d'ISO-8859-1 : ceux qui y sont restent, accents compris ; les autres sont remplacés par
	leur équivalent le plus proche (https://github.com/dascritch/machincast/issues/813)."""
	result = ""
	for character in title:
		result += _latin1_character(character)
	return result


@dataclass(frozen=True)
class Listening:
	"""Ce qu'un auditeur trouve sur l'URL de sortie (https://github.com/dascritch/machincast/issues/822)."""

	open: bool
	"""Le flux répond, avec du son."""
	title: str | None = None
	"""Le titre du flux, que le relais donne aux auditeurs ; None s'il ne le dit pas (en Ogg, il est dans le flux)."""
	status: int | None = None


STREAM_TITLE = re.compile(rb"StreamTitle='(?P<title>.*?)';", re.DOTALL)


def _title_of(block: bytes) -> str | None:
	found = STREAM_TITLE.search(block)
	if found is None:
		return None
	return found["title"].decode("utf-8", errors="replace")


def listen(url: str, timeout: float = TIMEOUT) -> Listening:
	"""Écoute l'URL de sortie comme le ferait un lecteur, puis la ferme : le relais répond 200 et donne du son, avec le
	titre en cours (ICY), ou non. Une URL qui ne répond pas, ou refusée, est fermée sans lever d'erreur."""
	parts = urlsplit(url)
	connection: http.client.HTTPConnection
	port = parts.port
	if parts.scheme == "https":
		connection = http.client.HTTPSConnection(parts.hostname or "", port, timeout=timeout)
	else:
		connection = http.client.HTTPConnection(parts.hostname or "", port, timeout=timeout)
	path = (parts.path) or ("/")
	try:
		connection.request("GET", path, headers={"Icy-MetaData": "1", "User-Agent": USER_AGENT})
		answer = connection.getresponse()
		if answer.status != 200:
			return Listening(False, None, answer.status)
		interval = answer.getheader("icy-metaint")
		if (interval is None) or (not interval.isdigit()):
			return Listening(len(answer.read(1)) > 0, None, 200)
		answer.read(int(interval))
		length = answer.read(1)
		if length == b"":
			return Listening(False, None, 200)
		return Listening(True, _title_of(answer.read(length[0] * 16)), 200)
	except (OSError, http.client.HTTPException):
		return Listening(False)
	finally:
		connection.close()


def occupied(destination: Destination) -> bool:
	"""Le point de diffusion est déjà pris : son URL de sortie donne du son (https://github.com/dascritch/machincast/issues/822),
	ce que Machin player vérifie après un refus 403 ou 409."""
	if destination.output_url == "":
		return False
	return listen(destination.output_url).open


class Refused(Exception):
	"""Le relais refuse la source, ou ne se joint pas : le message dit pourquoi ; status, le code de sa réponse."""

	def __init__(self, message: str, status: int | None = None) -> None:
		super().__init__(message)
		self.status = status

	def definitive(self) -> bool:
		"""Une erreur 4xx vient des réglages, mot de passe ou point de montage : réessayer n'y change rien. Une autre, ou
		aucune réponse, est une panne du relais ou du réseau (https://github.com/dascritch/machincast/issues/1115)."""
		return (self.status is not None) and (400 <= self.status < 500)


def _credentials(destination: Destination) -> str:
	pair = f"{destination.user}:{destination.password}".encode()
	return "Basic " + base64.b64encode(pair).decode("ascii")


def _socket(destination: Destination, timeout: float) -> socket.socket:
	connection = socket.create_connection((destination.host(), destination.port()), timeout=timeout)
	if not destination.secure():
		return connection
	return ssl.create_default_context().wrap_socket(connection, server_hostname=destination.host())


def trial(destination: Destination, stream_name: str, timeout: float = TIMEOUT) -> None:
	"""Ouvre une source sur le relais, puis la ferme aussitôt, sans rien envoyer : le relais l'accepte, ou Refused dit
	pourquoi (https://github.com/dascritch/machincast/issues/797)."""
	Source(destination, stream_name, timeout).close()


class Source:
	"""Une source ouverte sur le relais, qui reçoit le flux encodé."""

	def __init__(self, destination: Destination, stream_name: str, timeout: float = TIMEOUT) -> None:
		self.destination = destination
		try:
			self.connection = _socket(destination, timeout)
		except OSError as error:
			raise Refused(t("the relay cannot be reached: {error}").format(error=error)) from None
		headers = [
			f"PUT {destination.mount()} HTTP/1.1",
			f"Host: {destination.host()}:{destination.port()}",
			f"Authorization: {_credentials(destination)}",
			f"User-Agent: {USER_AGENT}",
			f"Content-Type: {FORMATS[destination.format].content_type}",
			"Ice-Public: 0",
			f"Ice-Name: {stream_name}",
			f"Ice-Audio-Info: bitrate={destination.bitrate}",
			"Expect: 100-continue",
		]
		try:
			self.connection.sendall(("\r\n".join(headers) + "\r\n\r\n").encode())
			status, reason = self._answer()
		except OSError as error:
			self.close()
			raise Refused(t("the relay does not answer: {error}").format(error=error)) from None
		if status not in (100, 200):
			self.close()
			raise Refused(
				t("the relay refused the source: {status} {reason}").format(status=status, reason=reason), status
			)

	def _answer(self) -> tuple[int, str]:
		"""Le code et la raison de la réponse du relais, lue jusqu'à la fin de ses en-têtes."""
		answer = b""
		while b"\r\n\r\n" not in answer:
			received = self.connection.recv(1024)
			if received == b"":
				raise OSError(t("connection closed"))
			answer += received
			if len(answer) > ANSWER_LIMIT:
				raise OSError(t("answer too long"))
		first = answer.split(b"\r\n", 1)[0].decode("latin-1")
		parts = first.split(" ", 2)
		if (len(parts) < 2) or (not parts[1].isdigit()):
			raise OSError(t("unexpected answer: {line}").format(line=first))
		reason = ""
		if len(parts) == 3:
			reason = parts[2]
		return int(parts[1]), reason

	def send(self, data: bytes) -> None:
		"""Envoie un morceau du flux ; lève OSError si le relais a coupé."""
		self.connection.sendall(data)

	def close(self) -> None:
		with contextlib.suppress(OSError):
			self.connection.close()


def update_title(destination: Destination, title: str, timeout: float = TIMEOUT) -> None:
	"""Le titre du flux, par l'administration du relais, translittéré en ISO-8859-1 si la destination le demande ;
	lève Refused si elle le refuse ou ne se joint pas."""
	song = title
	if destination.latin1_titles:
		song = latin1(title)
	query = urlencode({"mount": destination.mount(), "mode": "updinfo", "song": song, "charset": "UTF-8"})
	connection: http.client.HTTPConnection
	if destination.secure():
		connection = http.client.HTTPSConnection(destination.host(), destination.port(), timeout=timeout)
	else:
		connection = http.client.HTTPConnection(destination.host(), destination.port(), timeout=timeout)
	try:
		connection.request(
			"GET",
			f"/admin/metadata?{query}",
			headers={"Authorization": _credentials(destination), "User-Agent": USER_AGENT},
		)
		answer = connection.getresponse()
		answer.read()
	except OSError as error:
		raise Refused(t("the relay does not answer: {error}").format(error=error)) from None
	finally:
		connection.close()
	if answer.status != 200:
		raise Refused(
			t("the relay refused the title: {status} {reason}").format(status=answer.status, reason=answer.reason)
		)
