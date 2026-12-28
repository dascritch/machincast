"""L'adaptateur d'un serveur d'envoi (machincast_push_email.mailer), par la bibliothèque standard : smtplib."""

import smtplib
import ssl
from collections.abc import Mapping, Sequence
from email.message import EmailMessage

from machincast_push.api import Refused

from machincast_push_email.mailer import STARTTLS, TLS, Account
from machincast_push_email.texts import t

TIMEOUT = 20.0
"""Secondes laissées à chaque réponse du serveur."""


REASONS: dict[type[Exception], str] = {
	smtplib.SMTPAuthenticationError: "the server refuses the account “{account}”: {said}",
	ssl.SSLCertVerificationError: "the certificate of {host} is not valid: {said}",
}
"""Ce que veut dire une erreur du serveur ; une autre se dit telle quelle."""


class SmtpMailer:
	def send(
		self, account: Account, message: EmailMessage, sender: str, recipients: Sequence[str]
	) -> Mapping[str, str]:
		try:
			with _connected(account) as client:
				_introduce(client, account)
				return _reasons(client.send_message(message, sender, list(recipients)))
		except smtplib.SMTPRecipientsRefused as error:
			return _reasons(error.recipients)
		except OSError as error:
			said = str(error)
			if isinstance(error, smtplib.SMTPResponseException):
				said = _reason(error.smtp_code, error.smtp_error)
			reason = t(REASONS.get(type(error), "{said}"))
			raise Refused(reason.format(account=account.username, host=account.host, said=said)) from error


def _connected(account: Account) -> smtplib.SMTP:
	if account.security == TLS:
		return smtplib.SMTP_SSL(account.host, account.port, timeout=TIMEOUT, context=ssl.create_default_context())
	return smtplib.SMTP(account.host, account.port, timeout=TIMEOUT)


def _introduce(client: smtplib.SMTP, account: Account) -> None:
	"""Chiffre la connexion, puis ouvre le compte."""
	if account.security == STARTTLS:
		client.starttls(context=ssl.create_default_context())
	if account.username != "":
		client.login(account.username, account.password)


def _reason(code: int, text: bytes | str) -> str:
	if isinstance(text, bytes):
		text = text.decode("utf-8", errors="replace")
	return f"{code} {text}"


def _reasons(refused: Mapping[str, tuple[int, bytes]]) -> dict[str, str]:
	return {address: _reason(code, text) for address, (code, text) in refused.items()}
