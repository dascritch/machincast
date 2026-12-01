"""L'envoi d'un document par un canal, en HTTP (https://github.com/dascritch/machincast/issues/123).

Une tentative (attempt) envoie le document, encodé dans l'encodage du canal, par sa méthode, à son adresse, avec son type
de contenu et son authentification : Basic (identifiant et mot de passe), Bearer (jeton), ou des en-têtes libres. Une
réponse 2xx est un succès ; toute autre, comme une erreur de réseau, un échec. Chaque tentative attend au plus TIMEOUT.

deliver fait les tentatives du canal, séparées de son attente, jusqu'au premier succès. Les autres modes d'envoi (sftp,
S3, e-mail…) viendront avec leurs tickets. Un canal « implant » envoie à l'implant PHP du plugin (machincast_push.implant,
https://github.com/dascritch/machincast/issues/665).
"""

import base64
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass

from machincast_push import implant
from machincast_push.channels import IMPLANT, IMPLANT_TOKEN, PASSWORD, PRIVATE_KEY, TOKEN, Channel, header_values

TIMEOUT = 10.0
"""Le délai d'une tentative, en secondes."""
SCHEMES = ("http://", "https://")


@dataclass(frozen=True)
class Outcome:
	"""Le résultat d'un envoi : réussi ou non, le statut HTTP s'il y en a un, la raison de l'échec, les tentatives."""

	success: bool
	status: int | None = None
	reason: str = ""
	attempts: int = 1


def _secret(channel: Channel, name: str) -> str:
	value = channel.secrets.get(name)
	if isinstance(value, str):
		return value
	return ""


def request_headers(channel: Channel) -> dict[str, str]:
	"""Les en-têtes de la demande : le type de contenu, puis l'authentification du canal (channels.AUTHENTICATIONS)."""
	headers = {"Content-Type": channel.content_type, "User-Agent": "MachinCast push"}
	match channel.authentication:
		case "basic":
			pair = f"{channel.username}:{_secret(channel, PASSWORD)}".encode()
			headers["Authorization"] = f"Basic {base64.b64encode(pair).decode('ascii')}"
		case "bearer":
			headers["Authorization"] = f"Bearer {_secret(channel, TOKEN)}"
		case "headers":
			headers.update(header_values(channel))
	return headers


def post(url: str, body: bytes, headers: dict[str, str], method: str = "POST") -> Outcome:
	"""Une demande HTTP ; une réponse 2xx est un succès."""
	if not url.startswith(SCHEMES):
		return Outcome(success=False, reason=f"not an HTTP address: {url}")
	request = urllib.request.Request(url, data=body, headers=headers, method=method)
	try:
		with urllib.request.urlopen(request, timeout=TIMEOUT) as answer:
			status = int(answer.status)
	except urllib.error.HTTPError as error:
		return Outcome(success=False, status=error.code, reason=f"HTTP {error.code}")
	except (urllib.error.URLError, OSError, ValueError) as error:
		return Outcome(success=False, reason=str(getattr(error, "reason", error)))
	if 200 <= status < 300:
		return Outcome(success=True, status=status, reason=f"HTTP {status}")
	return Outcome(success=False, status=status, reason=f"HTTP {status}")


def implant_attempt(channel: Channel, document: str, instant: int) -> Outcome:
	"""Une tentative vers l'implant PHP du canal : le document, déposé sous son nom de fichier, signé de sa clé privée,
	à l'adresse du script, son jeton en argument (https://github.com/dascritch/machincast/issues/665)."""
	private_key = _secret(channel, PRIVATE_KEY)
	token = _secret(channel, IMPLANT_TOKEN)
	if (private_key == "") or (not implant.TOKEN.match(token)):
		return Outcome(success=False, reason="no implant generated for this channel")
	if not implant.FILE_NAME.match(channel.filename):
		return Outcome(success=False, reason=f"invalid file name: {channel.filename}")
	body = implant.payload({channel.filename: document.encode(channel.encoding, errors="replace")})
	return post(f"{channel.url}?{token}", body, implant.signed_headers(private_key, instant, body))


def attempt(channel: Channel, document: str) -> Outcome:
	"""Une tentative d'envoi, en HTTP ou vers l'implant PHP du canal."""
	if channel.transport == IMPLANT:
		return implant_attempt(channel, document, int(time.time()))
	body = document.encode(channel.encoding, errors="replace")
	return post(channel.url, body, request_headers(channel), channel.method)


def deliver(
	channel: Channel,
	document: str,
	wait: Callable[[float], bool],
	trying: Callable[[Channel, str], Outcome] = attempt,
) -> Outcome:
	"""Les tentatives du canal, séparées de son attente (wait rend vrai pour arrêter d'attendre et d'essayer), jusqu'au
	premier succès ; le résultat de la dernière."""
	outcome = Outcome(success=False, reason="no attempt")
	count = 0
	while count < channel.attempts:
		if (count > 0) and (wait(channel.delay)):
			return outcome
		count += 1
		found = trying(channel, document)
		outcome = Outcome(found.success, found.status, found.reason, count)
		if outcome.success:
			return outcome
	return outcome
