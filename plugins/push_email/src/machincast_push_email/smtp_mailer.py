"""L'adaptateur d'un serveur d'envoi (machincast_push_email.mailer), par la bibliothèque standard : smtplib."""

import smtplib
import ssl
from collections.abc import Mapping, Sequence
from email.message import EmailMessage

from machincast_push_email.mailer import STARTTLS, TLS, Account, Refused
from machincast_push_email.texts import t

TIMEOUT = 20.0
"""Secondes laissées à chaque réponse du serveur."""


class SmtpMailer:
	def send(
		self, account: Account, message: EmailMessage, sender: str, recipients: Sequence[str]
	) -> Mapping[str, str]:
		try:
			with _connection(account) as client:
				if account.username != "":
					client.login(account.username, account.password)
				return _reasons(client.send_message(message, sender, list(recipients)))
		except smtplib.SMTPAuthenticationError as error:
			raise Refused(
				t("the server refuses the account “{account}”: check its password").format(account=account.username)
			) from error
		except smtplib.SMTPRecipientsRefused as error:
			refused = [f"{address}: {reason}" for address, reason in _reasons(error.recipients).items()]
			raise Refused("; ".join(refused)) from error
		except smtplib.SMTPResponseException as error:
			raise Refused(_reason(error.smtp_code, error.smtp_error)) from error
		except ssl.SSLCertVerificationError as error:
			raise Refused(
				t("the certificate of {host} is not valid: {reason}").format(
					host=account.host, reason=error.verify_message
				)
			) from error
		except OSError as error:
			raise Refused(str(error)) from error


def _connection(account: Account) -> smtplib.SMTP:
	if account.security == TLS:
		return smtplib.SMTP_SSL(account.host, account.port, timeout=TIMEOUT, context=ssl.create_default_context())
	client = smtplib.SMTP(account.host, account.port, timeout=TIMEOUT)
	if account.security == STARTTLS:
		try:
			client.starttls(context=ssl.create_default_context())
		except BaseException:
			client.close()
			raise
	return client


def _reason(code: int, text: bytes | str) -> str:
	if isinstance(text, bytes):
		text = text.decode("utf-8", errors="replace")
	return f"{code} {text}"


def _reasons(refused: Mapping[str, tuple[int, bytes]]) -> dict[str, str]:
	return {address: _reason(code, text) for address, (code, text) in refused.items()}
