"""Le web, pour les modes d'envoi qui parlent à un service par HTTP (https://github.com/dascritch/machincast/issues/1152).

Web est leur port : ce que réalise machincast_push.http_transport.post, et, dans les scénarios, un service en mémoire
(tests/fake_web.py).
"""

import contextlib
import json
from collections.abc import Mapping
from typing import Any, Protocol

from machincast_push.transport import Outcome, Refused


class Web(Protocol):
	def __call__(self, url: str, body: bytes | None, headers: dict[str, str], method: str = "POST") -> Outcome:
		"""Une demande ; un succès est une réponse 2xx."""
		...


def ask(web: Web, url: str, headers: Mapping[str, str], value: Any = None) -> dict[str, Any]:
	"""Demande du JSON à un service, par un GET, ou par un POST qui lui en donne ; lève Refused."""
	if value is None:
		return accepted(web(url, None, dict(headers), "GET"))
	return accepted(web(url, json.dumps(value).encode(), {"Content-Type": "application/json", **headers}, "POST"))


def accepted(outcome: Outcome) -> dict[str, Any]:
	"""L'objet JSON d'une réponse, vide si ce n'en est pas un ; lève Refused si la demande a échoué, avec les mots du
	service : ce que sa réponse donne sous « message », sinon « error »."""
	found: dict[str, Any] = {}
	with contextlib.suppress(ValueError, TypeError):
		found = {**json.loads(outcome.body)}
	if outcome.success:
		return found
	explanation = (found.get("message")) or (found.get("error"))
	if isinstance(explanation, str):
		raise Refused(f"{outcome.reason}, {explanation}")
	raise Refused(outcome.reason)
