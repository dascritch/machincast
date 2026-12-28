"""Le port d'un serveur d'envoi d'e-mails (https://github.com/dascritch/machincast/issues/683). smtp_mailer.SmtpMailer le
réalise ; les scénarios jouent sur une doublure en mémoire."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from email.message import EmailMessage
from typing import Protocol

STARTTLS, TLS, CLEAR = "starttls", "tls", "none"
"""Le chiffrement : demandé une fois connecté, dès la connexion, ou aucun."""


@dataclass(frozen=True)
class Account:
	host: str
	port: int
	security: str = STARTTLS
	username: str = ""
	"""Vide pour un serveur qui n'en demande pas, comme celui d'un réseau local."""
	password: str = field(default="", repr=False)


class Refused(Exception):
	"""Le message n'est parti à personne, et pourquoi."""


class Mailer(Protocol):
	def send(
		self, account: Account, message: EmailMessage, sender: str, recipients: Sequence[str]
	) -> Mapping[str, str]:
		"""Envoie le message ; rend les destinataires que le serveur a refusés, et pourquoi. Lève Refused s'il n'est parti
		à aucun."""
		...
