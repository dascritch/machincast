"""Scénarios du plugin « push_mastodon » (https://github.com/dascritch/machincast/issues/685). La fenêtre, les publications et
les envois sont ceux de « push », dont les étapes servent ici (push_steps) ; Mastodon est en mémoire."""

import email
import json
from dataclasses import dataclass, field, replace
from email import policy
from email.message import EmailMessage
from typing import Any

from fake_web import FakeWeb
from machincast_push import model
from machincast_push.model import Destination
from machincast_push.rendering import Rendered
from machincast_push.transport import POINT, Outcome
from machincast_push_mastodon.transport import Mastodon
from push_steps import Context, eventually, save_parameter
from pytest_bdd import given, parsers, scenarios, then, when

from conftest import PLUGIN

scenarios(str(PLUGIN / "tests" / "features" / "push_mastodon.feature"))


def _json(value: Any, status: int = 200) -> Outcome:
	return Outcome(success=status == 200, status=status, reason=f"HTTP {status}", body=json.dumps(value).encode())


@dataclass
class FakeMastodon(FakeWeb):
	"""Un serveur Mastodon, et son seul compte."""

	server: str = ""
	account: str = ""
	token: str = ""
	longest: int | None = 500
	statuses: list[dict[str, Any]] = field(default_factory=list)
	media: list[tuple[str, str, bytes]] = field(default_factory=list)
	"""Chaque image reçue : son nom, sa description, son contenu."""

	def __call__(self, url: str, body: bytes | None, headers: dict[str, str], method: str = "POST") -> Outcome:
		super().__call__(url, body, headers, method)
		assert url.startswith(f"{self.server}/api/"), url
		name = url.rpartition("/")[2]
		if name == "instance":
			if self.longest is None:
				return _json({"error": "Record not found"}, 404)
			return _json({"configuration": {"statuses": {"max_characters": self.longest}}})
		if headers.get("Authorization") != f"Bearer {self.token}":
			return _json({"error": "The access token is invalid"}, 401)
		if name == "verify_credentials":
			return _json({"acct": self.account})
		if name == "media":
			self._keep(headers["Content-Type"], self.requests[-1].body)
			return _json({"id": str(len(self.media))})
		self.statuses.append(self.requests[-1].json())
		return _json({"id": "1"})

	def _keep(self, content_type: str, body: bytes) -> None:
		"""Relit le formulaire comme un serveur le relirait."""
		form = email.message_from_bytes(f"Content-Type: {content_type}\r\n\r\n".encode() + body, policy=policy.HTTP)
		parts = {}
		for part in form.iter_parts():
			assert isinstance(part, EmailMessage)
			parts[part.get_param("name", header="Content-Disposition")] = part
		description, file = parts["description"], parts["file"]
		content = file.get_payload(decode=True)
		assert (isinstance(content, bytes)) and (file.get_content_type() == "image/jpeg")
		text = description.get_payload(decode=True)
		assert isinstance(text, bytes)
		self.media.append((str(file.get_filename()), text.decode(), content))


@dataclass
class Bench:
	transport: Mastodon
	web: FakeMastodon
	destination: Destination
	outcome: Outcome | None = None

	def publish(self, *documents: Rendered) -> None:
		self.outcome = self.transport.attempt(self.destination, documents)

	def own(self, **changes: object) -> None:
		settings = {"mastodon": {**self.destination.settings["mastodon"], **changes}}
		self.destination = replace(self.destination, settings=settings)


def _text(text: str) -> Rendered:
	return Rendered("message.txt", "text/plain", text.encode())


@given(
	parsers.parse("le serveur « {server} » en mémoire, au compte « {account} » de jeton « {token} »"),
	target_fixture="bench",
)
def mastodon(context: Context, server: str, account: str, token: str) -> Bench:
	web = FakeMastodon(server=server, account=account, token=token)
	transport = Mastodon(web)
	context.points.subscribe("push_mastodon", POINT, lambda _data: transport)
	destination = Destination(
		"mastodon",
		transport="mastodon",
		url=server,
		attempts=1,
		delay=0.0,
		settings={"mastodon": {"gap": 0}},
		secrets={"mastodon": {"token": token}},
	)
	return Bench(transport, web, destination)


@given("la destination « mastodon » est enregistrée")
def stored(context: Context, bench: Bench) -> None:
	public = model.destination_public(bench.destination)
	save_parameter(context, model.DESTINATIONS, bench.destination.name, public, dict(bench.destination.secrets))


@given(parsers.parse("un serveur qui accepte {longest:d} caractères"))
def limit(bench: Bench, longest: int) -> None:
	bench.web.longest = longest


@given("un serveur qui ne dit pas sa limite")
def no_limit(bench: Bench) -> None:
	bench.web.longest = None


@given(parsers.parse("la visibilité « {visibility} »"))
def visibility(bench: Bench, visibility: str) -> None:
	bench.own(visibility=visibility)


@given(parsers.parse("le jeton enregistré « {token} »"))
def other_token(bench: Bench, token: str) -> None:
	bench.destination = replace(bench.destination, secrets={"mastodon": {"token": token}})


@when(parsers.re(r"la destination publie « (?P<text>[^»]+) »$"))
def publishes(bench: Bench, text: str) -> None:
	bench.publish(_text(text))


@when(parsers.parse("la destination publie {count:d} caractères"))
def publishes_long(bench: Bench, count: int) -> None:
	bench.publish(_text("x" * count))


@when(parsers.parse("la destination publie « {text} », avec l'image « {filename} » décrite par « {description} »"))
def publishes_image(bench: Bench, text: str, filename: str, description: str) -> None:
	described = Rendered(filename.replace(".jpg", ".txt"), "text/plain", description.encode())
	bench.publish(_text(text), Rendered(filename, "application/xml", b"\xff\xd8\r\n\x00"), described)


@then("rien n'est publié")
def nothing_published(bench: Bench) -> None:
	assert bench.web.statuses == []


@then(parsers.parse("Mastodon publie bientôt « {text} », de visibilité « {visibility} »"))
def published(bench: Bench, text: str, visibility: str) -> None:
	eventually(lambda: bench.web.statuses != [], "rien n'est publié")
	assert bench.web.statuses == [{"status": text, "media_ids": [], "visibility": visibility}]


@then(parsers.parse("le message publié a {count:d} caractères"))
def length(bench: Bench, count: int) -> None:
	(status,) = bench.web.statuses
	assert len(status["status"]) == count


@then(parsers.parse("la limite du serveur a été demandée {count:d} fois"))
def limit_asked(bench: Bench, count: int) -> None:
	assert len(bench.web.sent("GET", f"{bench.web.server}/api/v2/instance")) == count


@then(parsers.parse("l'image publiée est « {filename} », décrite par « {description} »"))
def image_published(bench: Bench, filename: str, description: str) -> None:
	assert bench.web.media == [(filename, description, b"\xff\xd8\r\n\x00")]


@then("le message publié porte cette image")
def image_attached(bench: Bench) -> None:
	assert [status["media_ids"] for status in bench.web.statuses] == [["1"]]


@then("les deux premières demandes portent la même clé, et la troisième une autre")
def idempotency(bench: Bench) -> None:
	keys = [
		request.headers["Idempotency-Key"] for request in bench.web.sent("POST", f"{bench.web.server}/api/v1/statuses")
	]
	assert (len(keys), keys[0] == keys[1], keys[1] == keys[2]) == (3, True, False)


@then(parsers.parse("l'envoi échoue, en disant « {reason} »"))
def fails(bench: Bench, reason: str) -> None:
	assert bench.outcome is not None
	assert (bench.outcome.success, bench.outcome.reason) == (False, reason)
