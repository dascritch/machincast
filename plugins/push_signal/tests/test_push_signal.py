"""Scénarios du plugin « push_signal » (https://github.com/dascritch/machincast/issues/686). La fenêtre, les publications et les
envois sont ceux de « push », dont les étapes servent ici (push_steps) ; la passerelle est en mémoire."""

import base64
import dataclasses
import json
import re
from dataclasses import dataclass, field
from typing import Any

from fake_web import FakeWeb
from machincast_push import model
from machincast_push.model import Destination
from machincast_push.rendering import Rendered
from machincast_push.transport import POINT, Outcome
from machincast_push_signal.transport import GATEWAY, Signal
from push_steps import Context, eventually, save_parameter
from pytest_bdd import given, parsers, scenarios, then, when

from conftest import PLUGIN

scenarios(str(PLUGIN / "tests" / "features" / "push_signal.feature"))

CONTACT = "Claire Martin, claire@radio.example"
FAREWELL = f"Pour ne plus recevoir ces messages, s'adresser à {CONTACT}."
"""La fin de chaque message (https://github.com/dascritch/machincast/issues/1192)."""


@dataclass
class FakeGateway(FakeWeb):
	number: str = ""
	unregistered: set[str] = field(default_factory=set)
	delivered: list[dict[str, Any]] = field(default_factory=list)

	def __call__(self, url: str, body: bytes | None, headers: dict[str, str], method: str = "POST") -> Outcome:
		super().__call__(url, body, headers, method)
		assert (method, url) == ("POST", f"{GATEWAY}/v2/send")
		message = self.requests[-1].json()
		assert message["number"] == self.number
		(recipient,) = message["recipients"]
		if recipient in self.unregistered:
			error = json.dumps({"error": "Failed to send\nUnregistered user\n"}).encode()
			return Outcome(success=False, status=400, reason="HTTP 400", body=error)
		self.delivered.append(message)
		return Outcome(success=True, status=201, reason="HTTP 201", body=b'{"timestamp": "1"}')


@dataclass
class Bench:
	transport: Signal
	web: FakeGateway
	destination: Destination = field(default_factory=lambda: Destination(""))
	outcome: Outcome | None = None
	now: float = 0.0
	"""En secondes."""

	def send(self, *documents: Rendered) -> None:
		self.outcome = self.transport.attempt(self.destination, documents)


@given(parsers.parse("une passerelle Signal en mémoire, au numéro « {number} »"), target_fixture="bench")
def gateway(context: Context, number: str) -> Bench:
	web = FakeGateway(number=number)
	bench = Bench(Signal(web, lambda: bench.now), web)
	context.points.subscribe("push_signal", POINT, lambda _data: bench.transport)
	return bench


@given(parsers.parse("la destination « {name} », de « {number} » à « {recipients} »"))
def signal_destination(context: Context, bench: Bench, name: str, number: str, recipients: str) -> None:
	own = {"number": number, "recipients": recipients, "contact": CONTACT}
	bench.destination = Destination(name, transport="signal", attempts=1, delay=0.0, settings={"signal": own})
	save_parameter(context, model.DESTINATIONS, name, model.destination_public(bench.destination), {})


def _set(bench: Bench, key: str, value: str) -> None:
	own = {**bench.destination.settings["signal"], key: value}
	bench.destination = dataclasses.replace(bench.destination, settings={"signal": own})


@given(parsers.re("son contact pour se désinscrire est « (?P<contact>.*) »$"))
@when(parsers.re("son contact pour se désinscrire est « (?P<contact>.*) »$"))
def contact(bench: Bench, contact: str) -> None:
	_set(bench, "contact", contact)


@given(parsers.parse("le numéro « {number} » n'est pas sur Signal"))
def unregistered(bench: Bench, number: str) -> None:
	bench.web.unregistered.add(number)


@when(parsers.re(r"la destination envoie « (?P<text>[^»]+) »$"))
def sends(bench: Bench, text: str) -> None:
	bench.send(Rendered("message.txt", "text/plain", text.encode()))


@when(parsers.parse("la destination envoie « {text} », avec l'image « {image} » et le calendrier « {calendar} »"))
def sends_files(bench: Bench, text: str, image: str, calendar: str) -> None:
	bench.send(
		Rendered("message.txt", "text/plain", text.encode()),
		Rendered(calendar, "text/calendar; charset=utf-8", b"BEGIN:VCALENDAR"),
		Rendered(image, "", b"image"),
	)


@then("aucun message n'est parti")
def nothing_sent(bench: Bench) -> None:
	assert bench.web.requests == []


@then(parsers.parse("la passerelle envoie bientôt « {text} » à « {recipient} »"))
def delivered(bench: Bench, text: str, recipient: str) -> None:
	eventually(lambda: bench.web.delivered != [], "aucun message")
	(message,) = bench.web.delivered
	assert (message["message"], message["recipients"], message["base64_attachments"]) == (
		f"{text}\n\n{FAREWELL}",
		[recipient],
		[],
	)


def _last_to(bench: Bench, recipient: str) -> str:
	return str([one["message"] for one in bench.web.delivered if one["recipients"] == [recipient]][-1])


@then(parsers.parse("le contact pour se désinscrire est rappelé à « {recipient} »"))
def reminded(bench: Bench, recipient: str) -> None:
	contact = bench.destination.settings["signal"]["contact"]
	assert _last_to(bench, recipient).endswith(f"\n\nPour ne plus recevoir ces messages, s'adresser à {contact}.")


@then(parsers.parse("« {recipient} » ne reçoit que « {text} »"))
def only(bench: Bench, recipient: str, text: str) -> None:
	assert _last_to(bench, recipient) == text


@when(parsers.parse("{days:d} jours passent"))
def days_pass(bench: Bench, days: int) -> None:
	bench.now += days * 24 * 3600


@when(parsers.parse("ses destinataires deviennent « {recipients} »"))
def new_recipients(bench: Bench, recipients: str) -> None:
	_set(bench, "recipients", recipients)


@when(parsers.parse("le numéro « {number} » arrive sur Signal"))
def registered(bench: Bench, number: str) -> None:
	bench.web.unregistered.remove(number)


@then(parsers.re(r"les destinataires servis sont (?P<names>.+)$"))
def served(bench: Bench, names: str) -> None:
	assert [message["recipients"][0] for message in bench.web.delivered] == re.findall(r"« ([^»]+) »", names)


@then("les pièces jointes sont :")
def attachments(bench: Bench, datatable: list[list[str]]) -> None:
	(message,) = bench.web.delivered
	found = []
	for attachment in message["base64_attachments"]:
		read = re.fullmatch(r"data:([^;]+);filename=([^;]+);base64,(.+)", attachment)
		assert read is not None, attachment
		found.append([read[2], read[1], base64.b64decode(read[3]).decode()])
	assert found == datatable[1:]


@then(parsers.re(r"l'envoi (?P<fate>réussit|échoue), en disant « (?P<reason>.+) »$"))
def outcome(bench: Bench, fate: str, reason: str) -> None:
	assert bench.outcome is not None
	assert (bench.outcome.success, bench.outcome.reason) == (fate == "réussit", reason)
