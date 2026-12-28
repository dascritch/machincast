"""Le web, pour les modes d'envoi qui parlent à un service par HTTP (https://github.com/dascritch/machincast/issues/1152).

Web est leur port : ce que réalise machincast_push.http_transport.post, et, dans les scénarios, un service en mémoire
(tests/fake_web.py).
"""

import dataclasses
import json
from collections.abc import Mapping
from typing import Any, Protocol

from machincast_push.transport import Outcome


class Web(Protocol):
	def __call__(self, url: str, body: bytes | None, headers: dict[str, str], method: str = "POST") -> Outcome:
		"""Une demande ; un succès est une réponse 2xx."""
		...


def ask(web: Web, url: str, headers: Mapping[str, str], value: Any = None) -> Outcome:
	"""Demande du JSON à un service, par un GET, ou par un POST qui lui en donne ; un échec dit aussi pourquoi, avec les
	mots du service."""
	if value is None:
		outcome = web(url, None, dict(headers), "GET")
	else:
		outcome = web(url, json.dumps(value).encode(), {"Content-Type": "application/json", **headers}, "POST")
	return explained(outcome)


def explained(outcome: Outcome) -> Outcome:
	"""Un échec, avec l'explication du service : ce que sa réponse en JSON donne sous « message », sinon « error »."""
	if outcome.success:
		return outcome
	found = answered(outcome)
	explanation = (found.get("message")) or (found.get("error"))
	if not isinstance(explanation, str):
		return outcome
	return dataclasses.replace(outcome, reason=f"{outcome.reason}, {explanation}")


def answered(outcome: Outcome) -> dict[str, Any]:
	"""L'objet JSON d'une réponse ; vide si ce n'en est pas un."""
	try:
		found = json.loads(outcome.body)
	except ValueError:
		return {}
	if isinstance(found, dict):
		return found
	return {}
