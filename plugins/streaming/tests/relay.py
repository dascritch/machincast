"""Un relais Icecast imité, pour les scénarios de la diffusion en stream
(https://github.com/dascritch/machincast/issues/386).

Il écoute sur 127.0.0.1, sans accès au réseau. Une source (PUT ou SOURCE) reçoit « 100 Continue », puis le relais garde
tout ce qu'elle envoie, jusqu'à ce qu'elle se ferme ; il la refuse avec la réponse du scénario, comme « 401
Unauthorized ». Une demande d'administration (GET /admin/metadata) est notée, avec son compte, et reçoit 200. Chaque
demande note le compte et le mot de passe qu'elle donne (Basic).

Un auditeur (GET sur un point de montage) reçoit 200 si une source ouverte y envoie son flux, ou si le scénario y a mis
une source de l'extérieur (occupied) ; sinon 404. Avec « Icy-MetaData: 1 », il reçoit TITLE_INTERVAL octets de son, à
mesure que la source les envoie, puis le dernier titre donné à l'administration, comme un relais Icecast
(https://github.com/dascritch/machincast/issues/822, https://github.com/dascritch/machincast/issues/1188). En Ogg, le
titre est dans le flux : il reçoit le son seul.
"""

import base64
import contextlib
import socket
import socketserver
import threading
from dataclasses import dataclass, field
from urllib.parse import parse_qs, urlsplit


@dataclass
class Source:
	mount: str
	content_type: str
	credentials: tuple[str, str]
	data: bytearray = field(default_factory=bytearray)
	open: bool = True


@dataclass(frozen=True)
class Title:
	mount: str
	song: str
	credentials: tuple[str, str]


def _credentials(headers: dict[str, str]) -> tuple[str, str]:
	value = headers.get("authorization", "")
	if not value.startswith("Basic "):
		return ("", "")
	user, _colon, password = base64.b64decode(value.removeprefix("Basic ")).decode().partition(":")
	return (user, password)


def _held(source: Source) -> bool:
	"""Cette source n'a pas encore envoyé de quoi donner le titre à un auditeur."""
	return (source.open) and (len(source.data) < TITLE_INTERVAL)


WITHOUT_ANSWER = "sans réponse"
"""Le refus d'un relais en panne, qui coupe la connexion sans rien répondre."""


TITLE_INTERVAL = 16000
"""Octets de son avant le titre, pour un auditeur : ceux d'Icecast."""


class Relay:
	def __init__(self) -> None:
		self.sources: list[Source] = []
		self.connections: list[socket.socket] = []
		"""Les connexions de ces sources, à couper."""
		self.titles: list[Title] = []
		self.refusal: str | None = None
		"""La réponse qui refuse les sources ; None, elles sont acceptées."""
		self.refused = 0
		"""Les sources refusées."""
		self.occupied: set[str] = set()
		"""Les points de montage qu'une autre source occupe, hors de ce relais imité."""
		self.song: dict[str, str] = {}
		"""Le dernier titre de chaque point de montage."""
		self.kept: dict[str, str] = {}
		"""Le titre que les auditeurs de ces points de montage reçoivent toujours, à la place du dernier donné."""
		self.lock = threading.Lock()
		self.arrived = threading.Condition(self.lock)
		"""Une source a envoyé du son, ou s'est fermée."""
		relay = self

		class Handler(socketserver.StreamRequestHandler):
			def handle(self) -> None:
				first = self.rfile.readline().decode("latin-1").strip()
				headers = {}
				while True:
					line = self.rfile.readline().decode("latin-1").strip()
					if line == "":
						break
					name, _colon, value = line.partition(":")
					headers[name.strip().lower()] = value.strip()
				method, path, _version = (first.split(" ") + ["", "", ""])[:3]
				if (method == "GET") and (path.startswith("/admin/")):
					relay._title(self, path, headers)
					return
				if method == "GET":
					relay._listener(self, path, headers)
					return
				relay._source(self, path, headers)

		self.server = socketserver.ThreadingTCPServer(("127.0.0.1", 0), Handler)
		self.server.daemon_threads = True
		self.thread = threading.Thread(target=self.server.serve_forever, args=(0.01,), daemon=True)
		self.thread.start()

	@property
	def port(self) -> int:
		return int(self.server.server_address[1])

	def _title(self, handler: socketserver.StreamRequestHandler, path: str, headers: dict[str, str]) -> None:
		query = parse_qs(urlsplit(path).query)
		with self.lock:
			self.titles.append(Title(query["mount"][0], query["song"][0], _credentials(headers)))
			self.song[query["mount"][0]] = query["song"][0]
		handler.wfile.write(b"HTTP/1.0 200 OK\r\nContent-Length: 0\r\n\r\n")

	def _listener(self, handler: socketserver.StreamRequestHandler, path: str, headers: dict[str, str]) -> None:
		mount = urlsplit(path).path
		with self.lock:
			sources = self.open_sources_locked(mount)
			on_air = (mount in self.occupied) or (sources != [])
		if not on_air:
			handler.wfile.write(b"HTTP/1.0 404 Not Found\r\nContent-Length: 0\r\n\r\n")
			return
		ogg = [source for source in sources if source.content_type == "application/ogg"] != []
		if (headers.get("icy-metadata") != "1") or (ogg):
			handler.wfile.write(b"HTTP/1.0 200 OK\r\nContent-Type: audio/mpeg\r\n\r\n" + b"\0" * 16)
			return
		handler.wfile.write(
			f"HTTP/1.0 200 OK\r\nContent-Type: audio/mpeg\r\nicy-metaint: {TITLE_INTERVAL}\r\n\r\n".encode()
		)
		with self.arrived:
			self.arrived.wait_for(lambda: [source for source in sources if _held(source)] == [])
			if [source for source in sources if not source.open] != []:
				return
			song = {**self.song, **self.kept}.get(mount, "")
		block = f"StreamTitle='{song}';".encode()
		block += b"\0" * (-len(block) % 16)
		handler.wfile.write(b"\0" * TITLE_INTERVAL + bytes([len(block) // 16]) + block)

	def open_sources_locked(self, mount: str) -> list[Source]:
		return [source for source in self.sources if (source.mount == mount) and (source.open)]

	def _source(self, handler: socketserver.StreamRequestHandler, path: str, headers: dict[str, str]) -> None:
		with self.lock:
			refusal = self.refusal
		if refusal is not None:
			with self.lock:
				self.refused += 1
			if refusal != WITHOUT_ANSWER:
				handler.wfile.write(f"HTTP/1.0 {refusal}\r\n\r\n".encode())
			return
		source = Source(path, headers.get("content-type", ""), _credentials(headers))
		with self.lock:
			self.sources.append(source)
			self.connections.append(handler.connection)
		handler.wfile.write(b"HTTP/1.1 100 Continue\r\n\r\n")
		handler.wfile.flush()
		while True:
			chunk = handler.connection.recv(65536)
			if chunk == b"":
				break
			with self.arrived:
				source.data.extend(chunk)
				self.arrived.notify_all()
		with self.arrived:
			source.open = False
			self.arrived.notify_all()

	def cut(self) -> None:
		"""Coupe les connexions des sources."""
		with self.lock:
			for connection in self.connections:
				with contextlib.suppress(OSError):
					connection.shutdown(socket.SHUT_RDWR)
			self.connections = []

	def open_sources(self, mount: str) -> list[Source]:
		with self.lock:
			found = []
			for source in self.sources:
				if (source.mount == mount) and (source.open):
					found.append(source)
			return found

	def received(self, mount: str) -> bytes:
		"""Tout ce que les sources de ce point ont envoyé."""
		with self.lock:
			data = bytearray()
			for source in self.sources:
				if source.mount == mount:
					data.extend(source.data)
			return bytes(data)

	def close(self) -> None:
		self.server.shutdown()
		self.server.server_close()
