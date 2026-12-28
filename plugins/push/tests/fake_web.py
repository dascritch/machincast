"""Le web en mémoire, doublure du port machincast_push.web.Web (https://github.com/dascritch/machincast/issues/1152) : il retient
chaque demande, et rend la réponse que le scénario a préparée."""

import json
from dataclasses import dataclass, field
from typing import Any

from machincast_push.transport import Outcome


@dataclass(frozen=True)
class Request:
	method: str
	url: str
	headers: dict[str, str]
	body: bytes

	def json(self) -> Any:
		return json.loads(self.body)


@dataclass
class FakeWeb:
	answers: dict[tuple[str, str], Outcome] = field(default_factory=dict)
	"""La réponse à une méthode et une adresse ; à toute autre, 404."""
	requests: list[Request] = field(default_factory=list)

	def __call__(self, url: str, body: bytes | None, headers: dict[str, str], method: str = "POST") -> Outcome:
		self.requests.append(Request(method, url, headers, (body) or (b"")))
		return self.answers.get((method, url), Outcome(success=False, status=404, reason="HTTP 404"))

	def answer(self, method: str, url: str, value: Any = None, status: int = 200) -> None:
		"""Prépare une réponse, en JSON si elle n'est pas déjà des octets."""
		body = value
		if not isinstance(value, bytes):
			body = json.dumps(value).encode()
		self.answers[method, url] = Outcome(
			success=200 <= status < 300, status=status, reason=f"HTTP {status}", body=body
		)

	def sent(self, method: str, url: str) -> list[Request]:
		return [request for request in self.requests if (request.method, request.url) == (method, url)]
