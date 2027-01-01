"""Scénarios du plugin « push_slack » (https://github.com/dascritch/machincast/issues/395). La fenêtre, les publications et
les envois sont ceux de « push », dont les étapes servent ici (push_steps) ; le canal Slack est en mémoire."""

import html
from dataclasses import dataclass, field, replace

from fake_web import FakeWeb
from machincast_push import model
from machincast_push.model import Destination
from machincast_push.rendering import Rendered
from machincast_push.transport import POINT, Outcome
from machincast_push_slack.transport import Slack
from push_steps import Context, eventually, save_parameter
from pytest_bdd import given, parsers, scenarios, then, when

from conftest import PLUGIN

scenarios(str(PLUGIN / "tests" / "features" / "push_slack.feature"))


@dataclass
class FakeChannel(FakeWeb):
	"""Un canal, derrière son webhook."""

	webhook: str = ""
	status: int = 200
	answers_with: str = "ok"
	failure: Outcome | None = None
	"""Une réponse qui ne vient pas de Slack."""
	posted: list[str] = field(default_factory=list)
	"""Les textes reçus, tels que Slack les reçoit."""

	def __call__(self, url: str, body: bytes | None, headers: dict[str, str], method: str = "POST") -> Outcome:
		super().__call__(url, body, headers, method)
		assert (method, url, headers["Content-Type"]) == ("POST", self.webhook, "application/json")
		sent = self.requests[-1].json()
		assert (sorted(sent), sent["mrkdwn"]) == (["mrkdwn", "text"], False)
		if self.failure is not None:
			return self.failure
		if sent["text"] == "":
			return Outcome(False, 400, "HTTP 400", body=b"no_text")
		success = self.status == 200
		if (success) and (self.answers_with == "ok"):
			self.posted.append(sent["text"])
		return Outcome(success, self.status, f"HTTP {self.status}", body=self.answers_with.encode())


@dataclass
class Bench:
	transport: Slack
	channel: FakeChannel
	destination: Destination
	outcome: Outcome | None = None

	def send(self, filename: str, content: bytes) -> None:
		self.outcome = self.transport.attempt(self.destination, [Rendered(filename, "text/plain", content)])


@given(parsers.parse("un canal Slack en mémoire, au webhook « {webhook} »"), target_fixture="bench")
def slack_channel(context: Context, webhook: str) -> Bench:
	channel = FakeChannel(webhook=webhook)
	transport = Slack(channel)
	context.points.subscribe("push_slack", POINT, lambda _data: transport)
	secrets = {"slack": {"webhook": webhook}}
	destination = Destination("equipe", "équipe", transport="slack", attempts=1, delay=0.0, secrets=secrets)
	return Bench(transport, channel, destination)


@given("la destination « équipe » est enregistrée")
def stored(context: Context, bench: Bench) -> None:
	public = model.destination_public(bench.destination)
	save_parameter(context, model.DESTINATIONS, "équipe", public, dict(bench.destination.secrets))


@given(parsers.parse("Slack répond « {answer} », au statut {status:d}"))
def refuses(bench: Bench, answer: str, status: int) -> None:
	bench.channel.answers_with, bench.channel.status = answer, status


@given("Slack redirige vers la même adresse en HTTPS")
def redirects(bench: Bench) -> None:
	bench.channel.failure = Outcome(False, 301, f"HTTP 301 → {bench.channel.webhook}")


@given("Slack est injoignable")
def unreachable(bench: Bench) -> None:
	bench.channel.failure = Outcome(False, reason="Connection refused")


@given(parsers.re(r"le webhook enregistré « ?(?P<webhook>.*) »$"))
def other_webhook(bench: Bench, webhook: str) -> None:
	bench.destination = replace(bench.destination, secrets={"slack": {"webhook": webhook}})


@when(parsers.re(r"la destination envoie « (?P<text>.+) »$"))
def sends(bench: Bench, text: str) -> None:
	bench.send("message.txt", text.encode())


@when(parsers.parse("j'essaie la destination avec « {text} »"))
def tries(bench: Bench, text: str) -> None:
	bench.transport.trial(bench.destination, [Rendered("message.txt", "text/plain", text.encode())])


@when(parsers.parse("la destination envoie {count:d} caractères"))
def sends_long(bench: Bench, count: int) -> None:
	bench.send("message.txt", b"x" * count)


@when(parsers.parse("la destination envoie l'image « {filename} »"))
def sends_image(bench: Bench, filename: str) -> None:
	bench.send(filename, b"\xff\xd8")


@then("le canal n'a rien reçu")
def nothing(bench: Bench) -> None:
	assert bench.channel.requests == []


@then(parsers.parse("le canal reçoit bientôt « {text} »"))
def receives(bench: Bench, text: str) -> None:
	eventually(lambda: bench.channel.posted != [], "aucun message")
	assert bench.channel.posted == [text]


@then(parsers.re(r"le canal affiche « (?P<text>.+) », sans mise en forme$"))
def shows(bench: Bench, text: str) -> None:
	"""Slack prend « & », « < » et « > » pour des commandes, sauf en entités."""
	(posted,) = bench.channel.posted
	assert html.unescape(posted) == text
	assert not any(
		character in posted.replace("&amp;", "").replace("&lt;", "").replace("&gt;", "") for character in "&<>"
	)


@then(parsers.parse("le canal reçoit {count:d} caractères"))
def length(bench: Bench, count: int) -> None:
	assert [len(text) for text in bench.channel.posted] == [count]


@then(parsers.re(r"l'envoi (?P<fate>réussit|échoue), en disant « (?P<reason>.+) »$"))
def outcome(bench: Bench, fate: str, reason: str) -> None:
	assert bench.outcome is not None
	assert (bench.outcome.success, bench.outcome.reason) == (fate == "réussit", reason)


@then(parsers.re(r"la fenêtre refuse « (?P<filename>[^»]+) » : « (?P<reason>.+) »$"))
def refused(bench: Bench, filename: str, reason: str) -> None:
	assert bench.transport.refusal(bench.destination, filename) == reason


@then(parsers.parse("la fenêtre accepte « {filename} »"))
def accepted(bench: Bench, filename: str) -> None:
	assert bench.transport.refusal(bench.destination, filename) == ""
