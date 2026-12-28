"""Le mode d'envoi « email » du plugin « push » (https://github.com/dascritch/machincast/issues/683).

Les documents d'une publication font un seul e-mail (machincast_push.api.compose) : « subject.txt » en donne l'objet, les
autres textes le corps, le premier « .html » sa version en HTML, et le reste, images comprises, les pièces jointes.
"""

import html
from collections.abc import Sequence
from email.message import EmailMessage
from email.utils import format_datetime, make_msgid, parseaddr
from typing import TYPE_CHECKING

from machincast_push.api import (
	Destination,
	File,
	Message,
	Messenger,
	Refused,
	delivered,
	farewell,
	recipients_of,
	suffix,
)

from machincast.clock import Clock
from machincast_push_email.mailer import CLEAR, STARTTLS, TLS, Account, Mailer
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


class Email(Messenger):
	name = "email"

	def __init__(self, mailer: Mailer, clock: Clock) -> None:
		self.mailer = mailer
		self.clock = clock

	def label(self) -> str:
		return t("E-mail")

	def send(self, destination: Destination, message: Message) -> str:
		recipients = recipients_of(destination.option(RECIPIENTS, ""))
		sender = parseaddr(destination.option(SENDER, ""))[1]
		if "@" not in sender:
			raise Refused(t("give the address of the sender"))
		written = self._written(destination, message, recipients)
		return delivered(recipients, self.mailer.send(account_of(destination), written, sender, recipients))

	def _written(self, destination: Destination, message: Message, recipients: Sequence[str]) -> EmailMessage:
		email = EmailMessage()
		email["Subject"] = _one_line((message.subject) or (destination.option(SUBJECT, "")) or ("MachinCast"))
		email["From"] = destination.option(SENDER, "")
		email["To"] = recipients[0]
		if len(recipients) > 1:
			# Ils ne se voient pas l'un l'autre : l'e-mail se dit adressé à l'expéditeur.
			email.replace_header("To", destination.option(SENDER, ""))
		email["Date"] = format_datetime(self.clock.now())
		email["Message-ID"] = make_msgid(domain="machincast")
		email["Auto-Submitted"] = "auto-generated"
		_fill(email, message, farewell(destination))
		return email

	def panel(self, editor: "Editor") -> "Panel":
		from machincast_push.api_panel import Field, FormPanel, contact_field

		securities = ((STARTTLS, "STARTTLS"), (TLS, "TLS"), (CLEAR, t("None: the password travels in clear")))
		fields = (
			Field(HOST, t("Sending server (SMTP)"), hint="smtp.radio.example"),
			Field(PORT, t("Port"), DEFAULT_PORT),
			Field(SECURITY, t("Encryption"), STARTTLS, choices=securities),
			Field(USERNAME, t("Username"), hint=t("empty for a server that asks for none")),
			Field(PASSWORD, t("Password"), secret=True),
			Field(SENDER, t("Sender"), hint="Radio <antenne@radio.example>"),
			Field(RECIPIENTS, t("Recipients"), hint=t("separated by commas; they do not see each other")),
			contact_field(),
			Field(SUBJECT, t("Subject"), hint=t("or the document {name}").format(name=SUBJECT_FILE)),
		)
		return FormPanel(editor, self.name, fields)


def _one_line(text: str) -> str:
	return " ".join(text.split())


def _fill(email: EmailMessage, message: Message, last: str) -> None:
	"""Le texte, la première page en HTML, qui le remplace dans les logiciels qui l'affichent, et les pièces jointes ;
	last finit les deux versions."""
	text = (message.text) or (t("See the attached files, or the version in HTML."))
	email.set_content(f"{text}\n\n{last}")
	files = [*message.images, *message.attachments]
	page = next((file for file in files if suffix(file.filename) == HTML), None)
	if page is not None:
		files.remove(page)
		shown = page.content.decode("utf-8", errors="replace")
		email.add_alternative(f"{shown}\n<p>{html.escape(last)}</p>", subtype="html")
	for file in files:
		_attach(email, file)


def _attach(email: EmailMessage, file: File) -> None:
	main, _slash, sub = file.content_type.partition("/")
	headers = []
	if file.description != "":
		headers.append(f"Content-Description: {_one_line(file.description)}")
	email.add_attachment(file.content, maintype=main, subtype=sub, filename=file.filename, headers=headers)
