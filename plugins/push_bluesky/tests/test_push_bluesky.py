"""Scénarios du plugin « push_bluesky » (https://github.com/dascritch/machincast/issues/684). La fenêtre, les publications et
les envois sont ceux de « push », dont les étapes servent ici (push_steps) ; Bluesky est en mémoire."""

import json
from dataclasses import dataclass, field, replace
from datetime import datetime
from typing import Any

from fake_web import FakeWeb
from machincast_push import model
from machincast_push.model import Destination
from machincast_push.rendering import Rendered
from machincast_push.transport import POINT, Outcome
from machincast_push_bluesky.transport import SERVER, Bluesky
from push_steps import PARIS, Context, eventually, save_parameter
from pytest_bdd import given, parsers, scenarios, then, when

from conftest import PLUGIN
from machincast.clock import FixedClock

scenarios(str(PLUGIN / "tests" / "features" / "push_bluesky.feature"))

DID = "did:plc:radio"


def _json(value: Any, status: int = 200) -> Outcome:
	return Outcome(success=status == 200, status=status, reason=f"HTTP {status}", body=json.dumps(value).encode())


@dataclass
class FakeBluesky(FakeWeb):
	"""Un serveur de Bluesky, et son seul compte."""

	handle: str = ""
	password: str = ""
	posts: list[dict[str, Any]] = field(default_factory=list)
	blobs: list[tuple[str, bytes]] = field(default_factory=list)

	def __call__(self, url: str, body: bytes | None, headers: dict[str, str], method: str = "POST") -> Outcome:
		super().__call__(url, body, headers, method)
		request = self.requests[-1]
		name = url.rpartition("/")[2]
		if name == "com.atproto.server.createSession":
			if request.json() != {"identifier": self.handle, "password": self.password}:
				return _json({"error": "AuthenticationRequired", "message": "Invalid identifier or password"}, 401)
			return _json({"accessJwt": "jeton", "did": DID, "handle": self.handle})
		if headers.get("Authorization") != "Bearer jeton":
			return _json({"error": "AuthMissing", "message": "Authentication Required"}, 401)
		if name == "com.atproto.repo.uploadBlob":
			self.blobs.append((headers["Content-Type"], request.body))
			return _json({"blob": {"$type": "blob", "mimeType": headers["Content-Type"], "ref": len(self.blobs)}})
		value = request.json()
		assert (name, value["repo"], value["collection"]) == (
			"com.atproto.repo.createRecord",
			DID,
			"app.bsky.feed.post",
		)
		if [blob for _kind, blob in self.blobs if len(blob) > 2_000_000] != []:
			return _json({"error": "InvalidRequest", "message": "blob too big (maximum 2000000, got 2000001)"}, 400)
		self.posts.append(value["record"])
		return _json({"uri": "at://…", "cid": "…"})


@dataclass
class Bench:
	transport: Bluesky
	web: FakeBluesky
	destination: Destination
	outcome: Outcome | None = None

	def publish(self, *documents: Rendered) -> None:
		self.outcome = self.transport.attempt(self.destination, documents)

	def post(self) -> dict[str, Any]:
		assert self.outcome is not None
		assert self.outcome.success, self.outcome
		(found,) = self.web.posts
		return found


def _text(text: str) -> Rendered:
	return Rendered("message.txt", "text/plain", text.encode())


@given(
	parsers.parse("Bluesky en mémoire, le {day} à {hour}, au compte « {handle} » de mot de passe « {password} »"),
	target_fixture="bench",
)
def bluesky(context: Context, day: str, hour: str, handle: str, password: str) -> Bench:
	web = FakeBluesky(handle=handle, password=password)
	clock = FixedClock(datetime.fromisoformat(f"{day}T{hour}").replace(tzinfo=PARIS))
	transport = Bluesky(web, clock)
	context.points.subscribe("push_bluesky", POINT, lambda _data: transport)
	own = {"handle": handle, "gap": 0}
	destination = Destination(
		"bluesky",
		transport="bluesky",
		attempts=1,
		delay=0.0,
		settings={"bluesky": own},
		secrets={"bluesky": {"password": password}},
	)
	return Bench(transport, web, destination)


@given(parsers.parse("la destination « bluesky », au plus un message par {minutes:d} minutes"))
def stored(context: Context, bench: Bench, minutes: int) -> None:
	assert bench.destination.settings["bluesky"]["gap"] == minutes
	public = model.destination_public(bench.destination)
	save_parameter(context, model.DESTINATIONS, bench.destination.name, public, dict(bench.destination.secrets))


@given(parsers.parse("le mot de passe enregistré « {password} »"))
def other_password(bench: Bench, password: str) -> None:
	bench.destination = replace(bench.destination, secrets={"bluesky": {"password": password}})


@given(parsers.parse("la destination à l'adresse « {url} »"))
def other_server(bench: Bench, url: str) -> None:
	bench.destination = replace(bench.destination, url=url)


@when(parsers.re(r"la destination publie « (?P<text>[^»]+) »$"))
def publishes(bench: Bench, text: str) -> None:
	bench.publish(_text(text))


@when(parsers.parse("la destination publie {count:d} fois « {word} »"))
def publishes_long(bench: Bench, count: int, word: str) -> None:
	bench.publish(_text(" ".join([word] * count)))


@when(parsers.parse("la destination publie « {text} », avec l'image « {filename} » décrite par « {description} »"))
def publishes_image(bench: Bench, text: str, filename: str, description: str) -> None:
	described = Rendered(filename.replace(".jpg", ".txt"), "text/plain", description.encode())
	bench.publish(_text(text), Rendered(filename, "application/xml", b"\xff\xd8"), described)


@when(parsers.parse("la destination publie « {text} », avec une image de {size:d} octets"))
def publishes_heavy_image(bench: Bench, text: str, size: int) -> None:
	bench.publish(_text(text), Rendered("affiche.jpg", "image/jpeg", bytes(size)))


@then("rien n'est publié")
def nothing_published(bench: Bench) -> None:
	assert bench.web.posts == []


@then(parsers.parse("Bluesky publie bientôt « {text} », daté du « {moment} »"))
def published(bench: Bench, text: str, moment: str) -> None:
	eventually(lambda: bench.web.posts != [], "rien n'est publié")
	assert bench.web.posts == [{"$type": "app.bsky.feed.post", "text": text, "createdAt": moment, "facets": []}]


@then("les liens sont :")
def links(bench: Bench, datatable: list[list[str]]) -> None:
	post = bench.post()
	raw = post["text"].encode()
	found = []
	for facet in post["facets"]:
		where, (feature,) = facet["index"], facet["features"]
		kind = feature["$type"].removeprefix("app.bsky.richtext.facet#")
		value = {"link": feature.get("uri"), "tag": feature.get("tag")}[kind]
		found.append([raw[where["byteStart"] : where["byteEnd"]].decode(), kind, value])
	assert found == datatable[1:]


@then(parsers.parse("le message publié a au plus {longest:d} caractères, et finit par « {end} »"))
def shortened(bench: Bench, longest: int, end: str) -> None:
	text = bench.post()["text"]
	assert (longest - 10 < len(text) <= longest, text.endswith(f" {end}")) == (True, True), text


@then(parsers.parse("l'image publiée est de type « {content_type} », décrite par « {description} »"))
def image_published(bench: Bench, content_type: str, description: str) -> None:
	assert bench.web.blobs == [(content_type, b"\xff\xd8")]
	(shown,) = bench.post()["embed"]["images"]
	assert (shown["alt"], shown["image"]["mimeType"]) == (description, content_type)


@then(parsers.parse("l'envoi échoue, en disant « {reason} »"))
def fails(bench: Bench, reason: str) -> None:
	assert bench.outcome is not None
	assert (bench.outcome.success, bench.outcome.reason) == (False, reason)


@then(parsers.parse("toutes les demandes vont à « {start} »"))
def goes_to(bench: Bench, start: str) -> None:
	assert bench.post()["text"] == "La matinale"
	assert [request.url for request in bench.web.requests if not request.url.startswith(start)] == []
	assert not start.startswith(SERVER)
