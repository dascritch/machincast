"""Scénarios du plugin « push_s3 » (https://github.com/dascritch/machincast/issues/682). La fenêtre, les publications et les
envois sont ceux de « push », dont les étapes servent ici (push_steps) ; le web est en mémoire (fake_web)."""

from dataclasses import dataclass, field
from datetime import UTC, datetime

from fake_web import FakeWeb
from machincast_push import model
from machincast_push.model import Destination
from machincast_push.rendering import Rendered
from machincast_push.transport import POINT, Outcome
from machincast_push_s3 import signature
from machincast_push_s3.transport import S3
from push_steps import PARIS, Context, eventually, save_parameter
from pytest_bdd import given, parsers, scenarios, then, when

from conftest import PLUGIN
from machincast.clock import FixedClock

scenarios(str(PLUGIN / "tests" / "features" / "push_s3.feature"))

SECRET = "secret/exemple"
CONTENTS = {"image": b"\xff\xd8", "rien": b""}


@dataclass
class Bench:
	transport: S3
	web: FakeWeb
	clock: FixedClock
	destination: Destination = field(default_factory=lambda: Destination(""))
	outcome: Outcome | None = None
	signed: str = ""


@given(parsers.parse("un web en mémoire, le {day} à {hour}"), target_fixture="bench")
def web(context: Context, day: str, hour: str) -> Bench:
	found = FakeWeb()
	clock = FixedClock(datetime.fromisoformat(f"{day}T{hour}").replace(tzinfo=PARIS))
	transport = S3(found, clock)
	context.points.subscribe("push_s3", POINT, lambda _data: transport)
	return Bench(transport, found, clock)


@given(
	parsers.re(r"la destination « (?P<name>[^»]+) », à l'adresse « (?P<url>[^»]+) »(?P<public>, lisible par tous)?$")
)
def storage_destination(context: Context, bench: Bench, name: str, url: str, public: str | None) -> None:
	own = {"access_key": "AKIDEXEMPLE", "region": "eu-west-3", "public": public is not None}
	secrets = {"s3": {"secret_key": SECRET}}
	bench.destination = Destination(
		name, transport="s3", url=url, attempts=1, delay=0.0, settings={"s3": own}, secrets=secrets
	)
	save_parameter(context, model.DESTINATIONS, name, model.destination_public(bench.destination), secrets)


@given(parsers.parse("l'adresse « {url} » accepte un objet"))
def accepts(bench: Bench, url: str) -> None:
	bench.web.answer("PUT", url, b"")


@given(parsers.parse("l'adresse « {url} » refuse par « {code} »"))
def refuses(bench: Bench, url: str, code: str) -> None:
	body = f'<?xml version="1.0"?><Error><Code>{code}</Code><Message>…</Message></Error>'
	bench.web.answer("PUT", url, body.encode(), 403)


@when(parsers.parse("la destination reçoit « {filename} »"))
def receives(bench: Bench, filename: str) -> None:
	bench.outcome = bench.transport.attempt(bench.destination, (Rendered(filename, "application/xml", b"<x/>"),))


@when(
	parsers.re(
		r"un objet est signé pour « (?P<url>[^»]+) », dans la région « (?P<region>[^»]+) », de type"
		r" « (?P<content_type>[^»]+) »(?P<public>, lisible par tous)? : « (?P<content>.+) »$"
	)
)
def signs(bench: Bench, url: str, region: str, content_type: str, public: str | None, content: str) -> None:
	headers = {"Content-Type": content_type}
	if public is not None:
		headers["x-amz-acl"] = "public-read"
	key = signature.Key("AKIDEXEMPLE", SECRET, region)
	body = CONTENTS.get(content, content.encode())
	found = signature.signed(key, "PUT", url, headers, body, bench.clock.now().astimezone(UTC))
	bench.signed = found["Authorization"].rpartition("Signature=")[2]


@then(parsers.parse("sa signature est « {expected} »"))
def signature_is(bench: Bench, expected: str) -> None:
	assert bench.signed == expected


@then(parsers.parse("l'objet « {url} » est bientôt « {text} », de type « {content_type} »"))
def stored(bench: Bench, url: str, text: str, content_type: str) -> None:
	eventually(lambda: bench.web.sent("PUT", url) != [], f"{bench.web.requests}")
	(request,) = bench.web.sent("PUT", url)
	assert (request.body.decode(), request.headers["Content-Type"]) == (text, content_type)


@then(parsers.parse("la demande va à « {url} »"))
def goes_to(bench: Bench, url: str) -> None:
	assert [request.url for request in bench.web.requests] == [url]


@then(parsers.parse("la demande a l'en-tête « {name} » valant « {value} »"))
def has_header(bench: Bench, name: str, value: str) -> None:
	(request,) = bench.web.requests
	assert request.headers[name] == value
	assert name in request.headers["Authorization"], "l'en-tête n'est pas signé"


@then("aucune demande ne contient la clé secrète")
def secret_kept(bench: Bench) -> None:
	assert bench.web.requests != []
	assert SECRET not in str(bench.web.requests)


@then(parsers.parse("l'envoi échoue, en disant « {reason} »"))
def fails(bench: Bench, reason: str) -> None:
	assert bench.outcome is not None
	assert (bench.outcome.success, reason in bench.outcome.reason) == (False, True), bench.outcome
