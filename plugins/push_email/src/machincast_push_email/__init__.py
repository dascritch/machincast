"""Le plugin « push_email » : un mode d'envoi de plus pour le plugin « push », par e-mail
(https://github.com/dascritch/machincast/issues/683).

Il répond au point « push.transports » de « push », dans Machin cast, où partent les envois, et dans Machin interface, où
la fenêtre de « push » montre ses champs. Il n'a ni fenêtre, ni table à lui.
"""

from machincast_push.api import POINT

from machincast.clock import SystemClock
from machincast.plugins import Plugin
from machincast_push_email.smtp_mailer import SmtpMailer
from machincast_push_email.transport import Email


def register(plugin: Plugin) -> None:
	transport = Email(SmtpMailer(), SystemClock())
	plugin.on(POINT, lambda _data: transport)
