"""Le mode d'envoi « signal » du plugin « push » (https://github.com/dascritch/machincast/issues/686).

Signal n'a pas d'API pour les programmes : les messages passent par une passerelle que l'administrateur installe,
signal-cli-rest-api (https://github.com/bbernhard/signal-cli-rest-api), avec un numéro à elle.
"""

import base64
import re
from typing import TYPE_CHECKING

from machincast_push.api import (
	Destination,
	File,
	Message,
	Messenger,
	Refused,
	Web,
	ask,
	delivered,
	farewell,
	recipients_of,
)

from machincast_push_signal.texts import t

if TYPE_CHECKING:
	from machincast_push.api_panel import Editor, Panel

NUMBER, RECIPIENTS = "number", "recipients"
GATEWAY = "http://127.0.0.1:8080"
TIMEOUT = 60.0
"""Secondes laissées à la passerelle : dans son mode ordinaire, elle lance un programme à chaque message."""


class Signal(Messenger):
	name = "signal"

	def __init__(self, web: Web) -> None:
		self.web = web

	def label(self) -> str:
		return "Signal"

	def send(self, destination: Destination, message: Message) -> str:
		# Une espace entre deux chiffres n'est que de la mise en forme ; un nom de groupe garde les siennes.
		recipients = recipients_of(re.sub(r"(?<=[+\d]) +(?=\d)", "", destination.option(RECIPIENTS, "")))
		url = f"{(destination.url.strip().rstrip('/')) or (GATEWAY)}/v2/send"
		value = {
			"message": f"{message.text}\n\n{farewell(destination)}".strip(),
			"number": destination.option(NUMBER, "").replace(" ", ""),
			"base64_attachments": [_attachment(file) for file in (*message.images, *message.attachments)],
		}
		refused = {}
		# Une demande par destinataire, pour savoir qui l'a reçu.
		for recipient in recipients:
			try:
				ask(self.web, url, {}, {**value, "recipients": [recipient]})
			except Refused as error:
				refused[recipient] = " ".join(str(error).split())
		return delivered(recipients, refused)

	def panel(self, editor: "Editor") -> "Panel":
		from machincast_push.api_panel import Field, FormPanel, contact_field

		fields = (
			Field(NUMBER, t("Number that sends"), hint="+33639981234"),
			Field(RECIPIENTS, t("Recipients"), hint=t("numbers or groups, separated by commas")),
			contact_field(),
		)
		note = t(
			"The messages go through a gateway, signal-cli-rest-api, that the administrator installs; the address is its"
			" own."
		)
		return FormPanel(editor, self.name, fields, address_hint=GATEWAY, note=note)


def _attachment(file: File) -> str:
	"""Un fichier, avec son type et son nom, comme la passerelle l'attend."""
	return f"data:{file.content_type};filename={file.filename};base64,{base64.b64encode(file.content).decode()}"
