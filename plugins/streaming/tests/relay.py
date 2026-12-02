"""Un relais Icecast imité, pour les scénarios de la diffusion en stream
(https://github.com/dascritch/machincast/issues/386).

Il écoute sur 127.0.0.1, sans accès au réseau. Une source (PUT ou SOURCE) reçoit « 100 Continue », puis le relais garde
tout ce qu'elle envoie, jusqu'à ce qu'elle se ferme ; il la refuse avec la réponse du scénario, comme « 401
Unauthorized ». Une demande d'administration (GET /admin/metadata) est notée, avec son compte, et reçoit 200. Chaque
demande note le compte et le mot de passe qu'elle donne (Basic).
"""

import base64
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


class Relay:
	def __init__(self) -> None:
		self.sources: list[Source] = []
		self.titles: list[Title] = []
		self.refusal: str | None = None
		"""La réponse qui refuse les sources ; None, elles sont acceptées."""
		self.lock = threading.Lock()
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
				if method == "GET":
					relay._title(self, path, headers)
					return
				relay._source(self, path, headers)

		self.server = socketserver.ThreadingTCPServer(("127.0.0.1", 0), Handler)
		self.server.daemon_threads = True
		self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
		self.thread.start()

	@property
	def port(self) -> int:
		return int(self.server.server_address[1])

	def _title(self, handler: socketserver.StreamRequestHandler, path: str, headers: dict[str, str]) -> None:
		query = parse_qs(urlsplit(path).query)
		with self.lock:
			self.titles.append(Title(query["mount"][0], query["song"][0], _credentials(headers)))
		handler.wfile.write(b"HTTP/1.0 200 OK\r\nContent-Length: 0\r\n\r\n")

	def _source(self, handler: socketserver.StreamRequestHandler, path: str, headers: dict[str, str]) -> None:
		with self.lock:
			refusal = self.refusal
		if refusal is not None:
			handler.wfile.write(f"HTTP/1.0 {refusal}\r\n\r\n".encode())
			return
		source = Source(path, headers.get("content-type", ""), _credentials(headers))
		with self.lock:
			self.sources.append(source)
		handler.wfile.write(b"HTTP/1.1 100 Continue\r\n\r\n")
		handler.wfile.flush()
		while True:
			chunk = handler.connection.recv(65536)
			if chunk == b"":
				break
			with self.lock:
				source.data.extend(chunk)
		with self.lock:
			source.open = False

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
