"""L'envoi en HTTP (https://github.com/dascritch/machincast/issues/123) : une demande par document, par la méthode de la
destination, à son adresse, où « {filename} » devient le nom du fichier du document, avec son type de contenu et
l'authentification de la destination : Basic (identifiant et mot de passe), Bearer (jeton), ou des en-têtes libres. La
première réponse qui n'est pas 2xx arrête la tentative. Chaque demande attend au plus TIMEOUT.
"""

import base64
import http.client
import urllib.error
import urllib.request
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any
from urllib.parse import urljoin, urlsplit

from machincast_push.model import Destination, choice, names, text
from machincast_push.rendering import Rendered
from machincast_push.texts import t
from machincast_push.transport import Outcome, Transport

if TYPE_CHECKING:
	from machincast_push.panel import Editor, Panel

NONE, BASIC, BEARER, HEADERS = "none", "basic", "bearer", "headers"
AUTHENTICATIONS = (NONE, BASIC, BEARER, HEADERS)
METHODS = ("POST", "PUT")
PASSWORD, TOKEN = "password", "token"
SECRET_HEADERS = "headers"
"""Les secrets de l'authentification : le mot de passe, le jeton, et la valeur de chaque en-tête libre, par son nom."""
FILE_NAME_PLACEHOLDER = "{filename}"
"""Dans l'adresse de la destination, le nom du fichier du document envoyé."""
TIMEOUT = 10.0
"""Le délai d'une demande, en secondes."""
LONGEST_ANSWER = 1024 * 1024
"""Octets gardés d'une réponse, au plus."""
SCHEMES = ("http://", "https://")


@dataclass(frozen=True)
class HttpSettings:
	"""Les réglages propres à l'HTTP ; absent ou invalide, chacun prend sa valeur par défaut."""

	method: str = "POST"
	authentication: str = NONE
	username: str = ""
	headers: tuple[str, ...] = ()
	"""Les noms des en-têtes libres ; leurs valeurs sont des secrets."""

	def public(self) -> dict[str, Any]:
		"""Tels qu'ils s'enregistrent."""
		return {
			"method": self.method,
			"authentication": self.authentication,
			"username": self.username,
			"headers": list(self.headers),
		}


def http_settings(settings: Mapping[str, Any]) -> HttpSettings:
	return HttpSettings(
		method=choice(settings.get("method"), METHODS, "POST"),
		authentication=choice(settings.get("authentication"), AUTHENTICATIONS, NONE),
		username=text(settings.get("username"), ""),
		headers=names(settings.get("headers")),
	)


def header_values(destination: Destination) -> dict[str, str]:
	"""La valeur de chaque en-tête libre de la destination, de ses secrets."""
	values = destination.secrets.get(SECRET_HEADERS)
	if not isinstance(values, dict):
		return {}
	names = http_settings(destination.settings).headers
	return {name: values[name] for name in names if isinstance(values.get(name), str)}


def authentication_headers(destination: Destination) -> dict[str, str]:
	"""Les en-têtes de l'authentification de la destination (AUTHENTICATIONS)."""
	settings = http_settings(destination.settings)
	headers: dict[str, str] = {}
	match settings.authentication:
		case "basic":
			pair = f"{settings.username}:{destination.secret(PASSWORD)}".encode()
			headers["Authorization"] = f"Basic {base64.b64encode(pair).decode('ascii')}"
		case "bearer":
			headers["Authorization"] = f"Bearer {destination.secret(TOKEN)}"
		case "headers":
			headers.update(header_values(destination))
	return headers


class NoRedirection(urllib.request.HTTPRedirectHandler):
	"""Une redirection est un échec (https://github.com/dascritch/machincast/issues/1143) : suivie, un POST repartirait
	en GET, sans son document, et la réponse 200 le ferait croire reçu."""

	def redirect_request(self, *_answer: object) -> None:
		return None


OPENER = urllib.request.build_opener(NoRedirection)


def _refusal(url: str, error: urllib.error.HTTPError) -> str:
	"""« HTTP 503 », ou « HTTP 301 → https://… », la nouvelle adresse, sans son argument, qui peut être un secret."""
	location = error.headers.get("Location")
	if location is None:
		return f"HTTP {error.code}"
	address = urlsplit(urljoin(url, location))._replace(query="", fragment="")
	return f"HTTP {error.code} → {address.geturl()}"


def post(
	url: str, body: bytes | None, headers: dict[str, str], method: str = "POST", timeout: float = TIMEOUT
) -> Outcome:
	"""Une demande HTTP ; une réponse 2xx est un succès."""
	if not url.startswith(SCHEMES):
		return Outcome(success=False, reason=f"not an HTTP address: {url}")
	request = urllib.request.Request(
		url, data=body, headers={"User-Agent": "MachinCast push", **headers}, method=method
	)
	try:
		with OPENER.open(request, timeout=timeout) as answer:
			status = int(answer.status)
			received = {name.lower(): value for name, value in answer.headers.items()}
			content = answer.read(LONGEST_ANSWER)
	except urllib.error.HTTPError as error:
		return Outcome(success=False, status=error.code, reason=_refusal(url, error), body=error.read(LONGEST_ANSWER))
	except (urllib.error.URLError, http.client.HTTPException, OSError, ValueError) as error:
		return Outcome(success=False, reason=str(getattr(error, "reason", error)))
	return Outcome(success=200 <= status < 300, status=status, reason=f"HTTP {status}", answer=received, body=content)


class Http(Transport):
	"""Le mode d'envoi par défaut."""

	name = "http"

	def label(self) -> str:
		return t("HTTP")

	def attempt(self, destination: Destination, documents: Sequence[Rendered]) -> Outcome:
		outcome = Outcome(success=False, reason="no document")
		method = http_settings(destination.settings).method
		for document in documents:
			headers = {"Content-Type": document.content_type, **authentication_headers(destination)}
			url = destination.url.replace(FILE_NAME_PLACEHOLDER, document.filename)
			outcome = post(url, document.content, headers, method)
			if not outcome.success:
				return Outcome(False, outcome.status, f"{document.filename}: {outcome.reason}")
		return outcome

	def panel(self, editor: "Editor") -> "Panel":
		from machincast_push.http_panel import HttpPanel

		return HttpPanel(editor)
