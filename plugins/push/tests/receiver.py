"""Un serveur HTTP local qui reçoit les envois du plugin « push », pour ses scénarios
(https://github.com/dascritch/machincast/issues/123).

Il note chaque demande, sa méthode, son chemin, ses en-têtes et son corps, et répond 200, ou 503 aux premières
demandes, ou à toutes, ou les redirige, selon ce que le scénario lui demande. Aucun accès au réseau : il écoute sur 127.0.0.1.
"""

import threading
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

REDIRECTED = "/nouveau/onair.xml"
"""Où le serveur redirige."""


@dataclass(frozen=True)
class Received:
	method: str
	path: str
	headers: dict[str, str]
	body: bytes


class Receiver:
	def __init__(self) -> None:
		self.received: list[Received] = []
		self.failures = 0
		"""Le nombre de demandes à refuser encore, par 503 ; -1 : toutes."""
		self.redirection = 0
		"""Le code qui redirige toutes les demandes vers REDIRECTED ; 0, aucune redirection."""
		self.answer = b""
		"""Le corps de ses réponses."""
		self.garbled = b""
		"""Une ligne qui n'est pas de l'HTTP, répondue à sa place ; vide, aucune."""
		self.lock = threading.Lock()
		receiver = self

		class Handler(BaseHTTPRequestHandler):
			def _receive(self) -> None:
				length = int(self.headers.get("Content-Length", "0"))
				body = self.rfile.read(length)
				headers = {}
				for name, value in self.headers.items():
					headers[name] = value
				with receiver.lock:
					receiver.received.append(Received(self.command, self.path, headers, body))
					status = 200
					if receiver.failures != 0:
						status = 503
						if receiver.failures > 0:
							receiver.failures -= 1
				if (receiver.redirection != 0) and (not self.path.startswith(REDIRECTED)):
					status = receiver.redirection
				if receiver.garbled != b"":
					self.wfile.write(receiver.garbled)
					return
				self.send_response(status)
				if status == receiver.redirection:
					self.send_header("Location", f"{REDIRECTED}?jeton=secret")
				self.send_header("Content-Length", str(len(receiver.answer)))
				self.end_headers()
				self.wfile.write(receiver.answer)

			def do_GET(self) -> None:
				self._receive()

			def do_POST(self) -> None:
				self._receive()

			def do_PUT(self) -> None:
				self._receive()

			def log_message(self, format: str, *args: object) -> None:
				return

		self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
		self.thread = threading.Thread(target=self.server.serve_forever, args=(0.01,), daemon=True)
		self.thread.start()

	def address(self, name: str) -> str:
		return f"http://127.0.0.1:{self.server.server_address[1]}/{name}"

	def all(self) -> list[Received]:
		with self.lock:
			return list(self.received)

	def shut_down(self) -> None:
		self.server.shutdown()
		self.server.server_close()
