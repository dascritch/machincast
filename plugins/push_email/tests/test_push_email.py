"""Scénarios du plugin « push_email » (https://github.com/dascritch/machincast/issues/683). La fenêtre, les publications et les
envois sont ceux de « push », dont les étapes servent ici (push_steps).

Le mode d'envoi joue sur un serveur en mémoire. L'adaptateur parle à un serveur lancé dans un fil, sur 127.0.0.1
(mail_server).
"""

import dataclasses
import email
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from email import policy
from email.message import EmailMessage

import pytest
from machincast_push import model
from machincast_push.api import Refused
from machincast_push.model import Destination
from machincast_push.rendering import Rendered
from machincast_push.transport import POINT, Outcome
from machincast_push_email.mailer import CLEAR, STARTTLS, Account, Mailer
from machincast_push_email.smtp_mailer import SmtpMailer
from machincast_push_email.transport import Email
from mail_server import MailServer
from push_steps import NOW, Context, eventually, save_parameter
from pytest_bdd import given, parsers, scenarios, then, when

from conftest import PLUGIN
from machincast.clock import FixedClock

scenarios(str(PLUGIN / "tests" / "features" / "push_email.feature"))

CONTACT = "Claire Martin, claire@radio.example"
FAREWELL = f"Pour ne plus recevoir ces messages, s'adresser à {CONTACT}."
"""La fin de chaque e-mail (https://github.com/dascritch/machincast/issues/1192)."""


@dataclass(frozen=True)
class Sent:
	account: Account
	message: EmailMessage
	recipients: tuple[str, ...]


@dataclass
class InMemoryMailer(Mailer):
	unknown: set[str] = field(default_factory=set)
	sent: list[Sent] = field(default_factory=list)

	def send(
		self, account: Account, message: EmailMessage, sender: str, recipients: Sequence[str]
	) -> Mapping[str, str]:
		"""Le message est relu comme il voyagerait."""
		read = email.message_from_bytes(message.as_bytes(), policy=policy.default)
		assert isinstance(read, EmailMessage)
		self.sent.append(Sent(account, read, tuple(recipients)))
		return {address: "550 inconnu" for address in recipients if address in self.unknown}


@dataclass
class Bench:
	transport: Email
	mailer: InMemoryMailer
	destination: Destination = field(default_factory=lambda: Destination(""))
	outcome: Outcome | None = None

	def last(self) -> Sent:
		eventually(lambda: self.mailer.sent != [], "aucun e-mail")
		return self.mailer.sent[-1]


@given("un serveur d'envoi en mémoire", target_fixture="bench")
def server(context: Context) -> Bench:
	mailer = InMemoryMailer()
	transport = Email(mailer, FixedClock(NOW))
	context.points.subscribe("push_email", POINT, lambda _data: transport)
	return Bench(transport, mailer)


@given(
	parsers.re(
		r"la destination « (?P<name>[^»]+) », de « (?P<sender>[^»]+) » à « (?P<recipients>[^»]+) »"
		r"(?:, d'objet « (?P<subject>[^»]+) »)?$"
	)
)
def email_destination(
	context: Context, bench: Bench, name: str, sender: str, recipients: str, subject: str | None
) -> None:
	own = {
		"host": "smtp.radio.example",
		"sender": sender,
		"recipients": recipients,
		"subject": (subject) or (""),
		"contact": CONTACT,
	}
	bench.destination = Destination(name, transport="email", attempts=1, delay=0.0, settings={"email": own})
	save_parameter(context, model.DESTINATIONS, name, model.destination_public(bench.destination), {})


@given(parsers.re("son contact pour se désinscrire est « (?P<contact>.*) »$"))
def contact(bench: Bench, contact: str) -> None:
	own = {**bench.destination.settings["email"], "contact": contact}
	bench.destination = dataclasses.replace(bench.destination, settings={"email": own})


@given(parsers.parse("le serveur ne connaît pas « {address} »"))
def unknown(bench: Bench, address: str) -> None:
	bench.mailer.unknown.add(address)


@when("la destination reçoit les documents :")
def receives(bench: Bench, datatable: list[list[str]]) -> None:
	documents = []
	for filename, content_type, content in datatable[1:]:
		documents.append(Rendered(filename, content_type, content.encode()))
	bench.outcome = bench.transport.attempt(bench.destination, documents)


@when("la destination reçoit un objet qui essaie d'ajouter un destinataire")
def injection(bench: Bench) -> None:
	subject = Rendered("subject.txt", "text/plain", b"Bonjour\r\nBcc: espion@ailleurs.example\r\n")
	bench.outcome = bench.transport.attempt(bench.destination, (subject, Rendered("corps.txt", "text/plain", b"x")))


@then("aucun e-mail n'est parti")
def nothing_sent(bench: Bench) -> None:
	assert bench.mailer.sent == []


@then(parsers.parse("un e-mail part bientôt à « {recipients} »"))
def sent_to(bench: Bench, recipients: str) -> None:
	found = bench.last()
	assert ", ".join(found.recipients) == recipients
	assert "Bcc" not in found.message
	assert len(bench.mailer.sent) == 1


@then("aucun des deux n'est nommé dans le message")
def hidden(bench: Bench) -> None:
	assert "presse.example" not in bench.last().message.as_string()


@then(parsers.parse("son objet est « {subject} »"))
def subject_is(bench: Bench, subject: str) -> None:
	assert bench.last().message["Subject"] == subject


def _body(message: EmailMessage, kind: str) -> str:
	part = message.get_body((kind,))
	assert part is not None
	return str(part.get_content()).strip()


@then(parsers.parse("son texte est « {text} »"))
def text_is(bench: Bench, text: str) -> None:
	assert _body(bench.last().message, "plain") == f"{text}\n\n{FAREWELL}"


@then(parsers.parse("son texte finit par « {text} »"))
def text_ends(bench: Bench, text: str) -> None:
	assert _body(bench.last().message, "plain").endswith(f"\n\n{text}")


@then(parsers.parse("sa version en HTML finit par « {text} »"))
def html_ends(bench: Bench, text: str) -> None:
	assert _body(bench.last().message, "html").endswith(text)


@then(parsers.parse("sa version en HTML commence par « {text} »"))
def html_is(bench: Bench, text: str) -> None:
	assert _body(bench.last().message, "html").startswith(f"{text}\n<p>")


@then("ses pièces jointes sont :")
def attachments(bench: Bench, datatable: list[list[str]]) -> None:
	found = []
	for part in bench.last().message.iter_attachments():
		content = part.get_content()
		if isinstance(content, bytes):
			content = content.decode()
		found.append([part.get_filename(), part.get_content_type(), content])
	assert found == datatable[1:]


@then(parsers.parse("la pièce jointe « {filename} » est décrite par « {text} »"))
def described(bench: Bench, filename: str, text: str) -> None:
	(part,) = bench.last().message.iter_attachments()
	assert (part.get_filename(), part["Content-Description"]) == (filename, text)


@then(parsers.re(r"l'envoi (?P<fate>réussit|échoue), en disant « (?P<reason>.+) »$"))
def outcome(bench: Bench, fate: str, reason: str) -> None:
	assert bench.outcome is not None
	assert (bench.outcome.success, bench.outcome.reason) == (fate == "réussit", reason)


@then(
	parsers.parse(
		"il est passé par « {host} », port {port:d}, en « {security} », au compte « {name} » de mot de passe « {password} »"
	)
)
def through(bench: Bench, host: str, port: int, security: str, name: str, password: str) -> None:
	assert bench.last().account == Account(host, port, security, name, password)


# ─── Un vrai serveur ───────────────────────────────────────


@dataclass
class Real:
	server: MailServer
	account: Account
	refusal: Refused | None = None
	refused: Mapping[str, str] = field(default_factory=dict)


@pytest.fixture
def real() -> Iterator[Real]:
	found = MailServer()
	yield Real(found, Account("127.0.0.1", found.port, CLEAR, "antenne", "secret"))
	found.stop()


@given("un vrai serveur d'envoi, sur ce poste")
def real_server(real: Real) -> None:
	return


OBSTACLES = {
	"un mauvais mot de passe": {"password": "faux"},
	"un chiffrement qu'il ne connaît pas": {"security": STARTTLS},
	"un serveur arrêté": {},
}


@given(parsers.re("(?P<obstacle>" + "|".join(OBSTACLES) + ")$"))
def obstacle(real: Real, obstacle: str) -> None:
	real.account = dataclasses.replace(real.account, **OBSTACLES[obstacle])
	if obstacle == "un serveur arrêté":
		real.server.stop()


@when(parsers.parse("j'envoie « {text} » à « {recipients} »"))
def sends(real: Real, text: str, recipients: str) -> None:
	message = EmailMessage()
	message["Subject"] = text
	message.set_content(text)
	try:
		real.refused = SmtpMailer().send(real.account, message, "antenne@radio.example", recipients.split(", "))
	except Refused as error:
		real.refusal = error


@then(parsers.parse("le serveur a reçu « {text} », pour « {recipients} »"))
def arrived(real: Real, text: str, recipients: str) -> None:
	assert real.refusal is None, real.refusal
	((found, content),) = real.server.received
	message = email.message_from_bytes(content, policy=policy.default)
	assert isinstance(message, EmailMessage)
	assert (", ".join(found), message["Subject"], _body(message, "plain")) == (recipients, text, text)


@then(parsers.parse("« {address} » est refusé : « {reason} »"))
def one_refused(real: Real, address: str, reason: str) -> None:
	assert real.refused == {address: reason}


@then(parsers.parse("l'e-mail est refusé, en disant « {reason} »"))
def all_refused(real: Real, reason: str) -> None:
	assert (real.refusal is not None) and (reason in str(real.refusal)), real.refusal
	assert real.server.received == []
