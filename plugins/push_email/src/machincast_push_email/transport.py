"""Le mode d'envoi « email » du plugin « push » (https://github.com/dascritch/machincast/issues/683).

Les documents d'une publication font un seul e-mail (machincast_push.api.compose) : « subject.txt » en donne l'objet, les
autres textes le corps, le premier « .html » sa version en HTML, et le reste, images comprises, les pièces jointes.
"""

import mimetypes
import re
from collections.abc import Sequence
from email.message import EmailMessage
from email.utils import format_datetime, make_msgid, parseaddr
from typing import TYPE_CHECKING

from machincast_push.api import Destination, Message, Outcome, Rendered, Transport, compose, suffix

from machincast.clock import Clock
from machincast_push_email.mailer import CLEAR, STARTTLS, TLS, Account, Mailer, Refused
from machincast_push_email.texts import t

if TYPE_CHECKING:
	from machincast_push.api_panel import Editor, Panel

HOST, PORT, SECURITY, USERNAME, PASSWORD = "host", "port", "security", "username", "password"
SENDER, RECIPIENTS, SUBJECT = "sender", "recipients", "subject"
SUBJECT_FILE = "subject.txt"
"""Le document qui donne l'objet, à la place de celui de la destination."""
HTML = ".html"
DEFAULT_PORT = 587


def account_of(destination: Destination) -> Account:
	return Account(
		host=destination.option(HOST, ""),
		port=destination.option(PORT, DEFAULT_PORT),
		security=destination.option(SECURITY, STARTTLS),
		username=destination.option(USERNAME, ""),
		password=destination.hidden(PASSWORD),
	)


def recipients_of(destination: Destination) -> list[str]:
	"""Les adresses, séparées de virgules ou de points-virgules."""
	return [one.strip() for one in re.split("[,;]", destination.option(RECIPIENTS, "")) if one.strip() != ""]


class Email(Transport):
	name = "email"
	message = True

	def __init__(self, mailer: Mailer, clock: Clock) -> None:
		self.mailer = mailer
		self.clock = clock

	def label(self) -> str:
		return t("E-mail")

	def attempt(self, destination: Destination, documents: Sequence[Rendered]) -> Outcome:
		recipients = recipients_of(destination)
		sender = parseaddr(destination.option(SENDER, ""))[1]
		wrong = [address for address in (sender, *recipients) if "@" not in address]
		if (recipients == []) or (wrong != []):
			return Outcome(success=False, reason=t("give the address of the sender, and those of the recipients"))
		if compose(documents).empty():
			return Outcome(success=True, reason=t("nothing to send, the documents are empty"))
		try:
			refused = self.mailer.send(
				account_of(destination), self._written(destination, documents, recipients), sender, recipients
			)
		except Refused as error:
			return Outcome(success=False, reason=str(error))
		reason = t("sent to {count} recipient(s)").format(count=len(recipients) - len(refused))
		for address, why in refused.items():
			# Pas un échec : une nouvelle tentative le renverrait aussi à ceux qui l'ont reçu.
			reason += "; " + t("refused: {address}, {reason}").format(address=address, reason=why)
		return Outcome(success=True, reason=reason)

	def _written(
		self, destination: Destination, documents: Sequence[Rendered], recipients: Sequence[str]
	) -> EmailMessage:
		subject, page, composed = _sorted(documents)
		email = EmailMessage()
		email["Subject"] = (_one_line(subject)) or (_one_line(destination.option(SUBJECT, ""))) or ("MachinCast")
		email["From"] = destination.option(SENDER, "")
		email["To"] = _addressed(destination, recipients)
		email["Date"] = format_datetime(self.clock.now())
		email["Message-ID"] = make_msgid(domain="machincast")
		email["Auto-Submitted"] = "auto-generated"
		email.set_content((composed.text) or (_substitute(composed, page)))
		if page != "":
			email.add_alternative(page, subtype="html")
		for image in composed.images:
			_attach(email, image.filename, image.content_type, image.content, image.description)
		for attachment in composed.attachments:
			_attach(email, attachment.filename, attachment.content_type, attachment.content)
		return email

	def panel(self, editor: "Editor") -> "Panel":
		from machincast_push.api_panel import Field, FormPanel

		securities = ((STARTTLS, "STARTTLS"), (TLS, "TLS"), (CLEAR, t("None: the password travels in clear")))
		fields = (
			Field(HOST, t("Sending server (SMTP)"), hint="smtp.radio.example"),
			Field(PORT, t("Port"), DEFAULT_PORT),
			Field(SECURITY, t("Encryption"), STARTTLS, choices=securities),
			Field(USERNAME, t("Username"), hint=t("empty for a server that asks for none")),
			Field(PASSWORD, t("Password"), secret=True),
			Field(SENDER, t("Sender"), hint="Radio <antenne@radio.example>"),
			Field(RECIPIENTS, t("Recipients"), hint=t("separated by commas; they do not see each other")),
			Field(SUBJECT, t("Subject"), hint=t("or the document {name}").format(name=SUBJECT_FILE)),
		)
		return FormPanel(editor, self.name, fields)


def _sorted(documents: Sequence[Rendered]) -> tuple[str, str, Message]:
	"""L'objet que donnent les documents, la page en HTML, vides sans eux, et ce que font les autres."""
	subject, page = "", ""
	others = []
	for document in documents:
		text = document.content.decode("utf-8", errors="replace")
		match document.filename:
			case "subject.txt":
				subject = text
			case name if (suffix(name) == HTML) and (page == ""):
				page = text
			case _:
				others.append(document)
	return subject, page, compose(others)


def _one_line(text: str) -> str:
	return " ".join(text.split())


def _addressed(destination: Destination, recipients: Sequence[str]) -> str:
	"""À qui l'e-mail se dit adressé : plusieurs destinataires ne se voient pas l'un l'autre."""
	if len(recipients) == 1:
		return recipients[0]
	return destination.option(SENDER, "")


def _substitute(composed: Message, page: str) -> str:
	"""Le texte d'un e-mail qui n'en a pas."""
	if page != "":
		return t("This message is in HTML.")
	names = [image.filename for image in composed.images] + [document.filename for document in composed.attachments]
	return t("Attached: {names}").format(names=", ".join(names))


def _attach(email: EmailMessage, filename: str, content_type: str, content: bytes, description: str = "") -> None:
	kind = content_type.partition(";")[0].strip()
	if kind.count("/") != 1:
		kind = (mimetypes.guess_type(filename)[0]) or ("application/octet-stream")
	main, _slash, sub = kind.partition("/")
	headers = []
	if description != "":
		headers.append(f"Content-Description: {_one_line(description)}")
	email.add_attachment(content, maintype=main, subtype=sub, filename=filename, headers=headers)
