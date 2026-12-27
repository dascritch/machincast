"""L'envoi des documents d'une publication à une destination (https://github.com/dascritch/machincast/issues/123).

Une tentative (attempt) envoie tous les documents à la destination :

- en HTTP, une demande par document, par la méthode de la destination, à son adresse, où « {filename} » devient le nom
  du fichier du document, avec son type de contenu et l'authentification de la destination : Basic (identifiant et mot
  de passe), Bearer (jeton), ou des en-têtes libres ; la première réponse qui n'est pas 2xx arrête la tentative ;
- vers l'implant PHP (machincast_push.implant, https://github.com/dascritch/machincast/issues/665), une seule demande,
  qui dépose tous les documents ensemble, signée de la clé privée de la destination.

Chaque demande attend au plus TIMEOUT. deliver fait les tentatives de la destination, séparées de son attente, jusqu'au
premier succès. Les autres modes d'envoi (sftp, S3, e-mail…) viendront avec leurs tickets.
"""

import base64
import dataclasses
import getpass
import json
import os
import tempfile
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from machincast_push import implant
from machincast_push.model import (
	FILE_NAME_PLACEHOLDER,
	IMPLANT,
	IMPLANT_TOKEN,
	LOCAL,
	PASSWORD,
	PRIVATE_KEY,
	TOKEN,
	Destination,
	header_values,
)
from machincast_push.rendering import Rendered

LOCAL_ROOT = Path(tempfile.gettempdir())
"""Où le test local écrit : un répertoire par compte, machincast-push-<compte>, puis un par destination."""
TEST_FILE = "machincast_test.json"
"""Le document d'essai de « Tester la destination », d'un nom que l'implant PHP accepte."""
TIMEOUT = 10.0
"""Le délai d'une demande, en secondes."""
SCHEMES = ("http://", "https://")


@dataclass(frozen=True)
class Outcome:
	"""Le résultat d'un envoi : réussi ou non, le statut HTTP s'il y en a un, la raison de l'échec, les tentatives."""

	success: bool
	status: int | None = None
	reason: str = ""
	attempts: int = 1
	implant_version: int | None = None
	"""La version que l'implant PHP donne dans sa réponse, s'il la donne
	(https://github.com/dascritch/machincast/issues/781)."""


def _version(value: str | None) -> int | None:
	if (value is None) or (not value.strip().isdigit()):
		return None
	return int(value.strip())


def _secret(destination: Destination, name: str) -> str:
	value = destination.secrets.get(name)
	if isinstance(value, str):
		return value
	return ""


def authentication_headers(destination: Destination) -> dict[str, str]:
	"""Les en-têtes de l'authentification de la destination (model.AUTHENTICATIONS)."""
	headers: dict[str, str] = {}
	match destination.authentication:
		case "basic":
			pair = f"{destination.username}:{_secret(destination, PASSWORD)}".encode()
			headers["Authorization"] = f"Basic {base64.b64encode(pair).decode('ascii')}"
		case "bearer":
			headers["Authorization"] = f"Bearer {_secret(destination, TOKEN)}"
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


def post(url: str, body: bytes, headers: dict[str, str], method: str = "POST") -> Outcome:
	"""Une demande HTTP ; une réponse 2xx est un succès."""
	if not url.startswith(SCHEMES):
		return Outcome(success=False, reason=f"not an HTTP address: {url}")
	request = urllib.request.Request(
		url, data=body, headers={"User-Agent": "MachinCast push", **headers}, method=method
	)
	try:
		with OPENER.open(request, timeout=TIMEOUT) as answer:
			status = int(answer.status)
			version = _version(answer.headers.get(implant.VERSION_HEADER))
	except urllib.error.HTTPError as error:
		return Outcome(success=False, status=error.code, reason=_refusal(url, error))
	except (urllib.error.URLError, OSError, ValueError) as error:
		return Outcome(success=False, reason=str(getattr(error, "reason", error)))
	if 200 <= status < 300:
		return Outcome(success=True, status=status, reason=f"HTTP {status}", implant_version=version)
	return Outcome(success=False, status=status, reason=f"HTTP {status}", implant_version=version)


def implant_attempt(destination: Destination, documents: Sequence[Rendered], instant: int) -> Outcome:
	"""Une tentative vers l'implant PHP : tous les documents dans une seule demande, signée de la clé privée de la
	destination, à l'adresse du script, son jeton en argument (https://github.com/dascritch/machincast/issues/665)."""
	private_key = _secret(destination, PRIVATE_KEY)
	token = _secret(destination, IMPLANT_TOKEN)
	if (private_key == "") or (not implant.TOKEN.match(token)):
		return Outcome(success=False, reason="no implant generated for this destination")
	files = {}
	for document in documents:
		if not implant.FILE_NAME.match(document.filename):
			return Outcome(success=False, reason=f"invalid file name: {document.filename}")
		files[document.filename] = document.content
	body = implant.payload(files)
	return post(f"{destination.url}?{token}", body, implant.signed_headers(private_key, instant, body))


def http_attempt(destination: Destination, documents: Sequence[Rendered]) -> Outcome:
	"""Une tentative en HTTP : une demande par document, jusqu'au premier échec."""
	outcome = Outcome(success=False, reason="no document")
	for document in documents:
		headers = {"Content-Type": document.content_type, **authentication_headers(destination)}
		url = destination.url.replace(FILE_NAME_PLACEHOLDER, document.filename)
		outcome = post(url, document.content, headers, destination.method)
		if not outcome.success:
			return Outcome(False, outcome.status, f"{document.filename}: {outcome.reason}")
	return outcome


def local_directory(destination: Destination) -> Path:
	"""Le répertoire du test local de la destination : /tmp/machincast-push-<compte>/<destination>. Un répertoire par
	compte : le service de diffusion et l'interface, sous deux comptes, n'écrivent pas l'un chez l'autre."""
	return LOCAL_ROOT / f"machincast-push-{getpass.getuser()}" / destination.name


def plain_name(filename: str) -> bool:
	"""Un nom de fichier seul, qui reste dans son répertoire : ni chemin, ni fichier caché."""
	return (filename != "") and (Path(filename).name == filename) and (not filename.startswith("."))


def local_attempt(destination: Destination, documents: Sequence[Rendered]) -> Outcome:
	"""Le test local : chaque document écrit dans le répertoire de la destination, d'un coup, par un renommage ; rien
	n'est envoyé. Ce sont des fichiers temporaires, hors de la liste des fichiers de MachinCast."""
	directory = local_directory(destination)
	for document in documents:
		if not plain_name(document.filename):
			return Outcome(success=False, reason=f"invalid file name: {document.filename}")
	try:
		directory.mkdir(parents=True, exist_ok=True)
		for document in documents:
			temporary = directory / f".{document.filename}.tmp"
			temporary.write_bytes(document.content)
			os.replace(temporary, directory / document.filename)  # fichier de MachinCast : test local, dans /tmp
	except OSError as error:
		return Outcome(success=False, reason=str(error))
	return Outcome(success=True, reason=f"written in {directory}")


def trial_document(instant: str) -> Rendered:
	"""Le document d'essai de « Tester la destination »."""
	body = json.dumps({"machincast": "test", "time": instant}) + "\n"
	return Rendered(TEST_FILE, "application/json", body.encode("utf-8"))


def attempt(destination: Destination, documents: Sequence[Rendered]) -> Outcome:
	"""Une tentative d'envoi de tous les documents, en HTTP, vers l'implant PHP, ou en test local."""
	if destination.transport == IMPLANT:
		return implant_attempt(destination, documents, int(time.time()))
	if destination.transport == LOCAL:
		return local_attempt(destination, documents)
	return http_attempt(destination, documents)


def deliver(
	destination: Destination,
	documents: Sequence[Rendered],
	wait: Callable[[float], bool],
	trying: Callable[[Destination, Sequence[Rendered]], Outcome] = attempt,
) -> Outcome:
	"""Les tentatives de la destination, séparées de son attente (wait rend vrai pour arrêter d'attendre et d'essayer),
	jusqu'au premier succès ; le résultat de la dernière."""
	outcome = Outcome(success=False, reason="no attempt")
	count = 0
	while count < destination.attempts:
		if (count > 0) and (wait(destination.delay)):
			return outcome
		count += 1
		found = trying(destination, documents)
		outcome = dataclasses.replace(found, attempts=count)
		if outcome.success:
			return outcome
	return outcome
