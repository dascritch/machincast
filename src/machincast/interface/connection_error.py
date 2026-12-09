"""Ce qu'une connexion ratée à un stream veut dire (https://github.com/dascritch/machincast/issues/803).

GStreamer lit un stream par souphttpsrc. Une réponse HTTP en erreur, il la dit dans le détail de son message
d'erreur : « Not Found (404), URL: … ». http_status en tire le code et son message, « HTTP 404 Not Found ». Une
erreur réseau, il ne la dit pas : « Internal data stream error. ». Diagnosis interroge alors le réseau lui-même, dans un
fil à part, sans bloquer l'interface : le nom du serveur, puis une connexion à son port, chacune bornée par
NETWORK_DELAY.
"""

import re
import socket
import threading
from urllib.parse import urlsplit

from machincast.i18n import _

HTTP_DETAIL = re.compile(r"^(?P<reason>[^\n(]*?) \((?P<code>\d{3})\), URL:", re.MULTILINE)
"""Le détail d'une réponse HTTP en erreur, dans le message de souphttpsrc."""
NETWORK_DELAY = 5.0
"""Secondes au plus pour chaque question au réseau."""
PORTS = {"http": 80, "https": 443}


def http_status(debug: str | None) -> str | None:
	"""« HTTP 404 Not Found », d'après le détail d'une erreur de souphttpsrc ; None sans réponse HTTP en erreur."""
	if debug is None:
		return None
	found = HTTP_DETAIL.search(debug)
	if found is None:
		return None
	return _("HTTP {code} {reason}").format(code=found.group("code"), reason=found.group("reason").strip())


def network_error(address: str, delay: float = NETWORK_DELAY) -> str | None:
	"""Ce que le réseau dit de l'adresse : nom introuvable, connexion refusée, pas de réponse ; None si son serveur
	accepte la connexion, ou si l'adresse n'est pas en HTTP."""
	parts = urlsplit(address)
	host = parts.hostname
	if (parts.scheme not in PORTS) or (host is None):
		return None
	try:
		port = (parts.port) or (PORTS[parts.scheme])
	except ValueError:
		return _("invalid port in the address")
	try:
		socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
	except socket.gaierror:
		return _("server name not found: {host}").format(host=host)
	try:
		with socket.create_connection((host, port), timeout=delay):
			return None
	except ConnectionRefusedError:
		return _("connection refused by {host}:{port}").format(host=host, port=port)
	except TimeoutError:
		return _("no answer from {host}:{port} within {delay} s").format(host=host, port=port, delay=round(delay))
	except OSError as error:
		return _("{host}:{port} unreachable: {error}").format(host=host, port=port, error=(error.strerror) or (error))


class Diagnosis:
	"""Le diagnostic réseau d'une adresse, dans un fil à part : result est None tant qu'il cherche, puis son verdict,
	ou le message de GStreamer si le réseau ne trouve rien à redire."""

	def __init__(self, address: str, fallback: str, delay: float = NETWORK_DELAY) -> None:
		self.result: str | None = None
		self._address, self._fallback, self._delay = address, fallback, delay
		threading.Thread(target=self._run, daemon=True).start()

	def _run(self) -> None:
		self.result = (network_error(self._address, self._delay)) or (self._fallback)
