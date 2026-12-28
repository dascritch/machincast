"""Le mode d'envoi « signal » du plugin « push » (https://github.com/dascritch/machincast/issues/686).

Signal n'a pas d'API pour les programmes : les messages passent par une passerelle que l'administrateur installe,
signal-cli-rest-api (https://github.com/bbernhard/signal-cli-rest-api), avec un numéro à elle.
"""

import base64
import re
from collections.abc import Sequence
from typing import TYPE_CHECKING

from machincast_push.api import Destination, Message, Outcome, Rendered, Transport, Web, ask, compose

from machincast_push_signal.texts import t

if TYPE_CHECKING:
	from machincast_push.api_panel import Editor, Panel

NUMBER, RECIPIENTS = "number", "recipients"
GATEWAY = "http://127.0.0.1:8080"
TIMEOUT = 60.0
"""Secondes laissées à la passerelle : dans son mode ordinaire, elle lance un programme à chaque message."""


def recipients_of(destination: Destination) -> list[str]:
	"""Les numéros et les groupes, séparés de virgules ; « +33 6 39 98 12 34 » devient « +33639981234 »."""
	# Une espace entre deux chiffres n'est que de la mise en forme ; un nom de groupe garde les siennes.
	recipients = re.sub(r"(?<=[+\d]) +(?=\d)", "", destination.option(RECIPIENTS, ""))
	return [one.strip() for one in recipients.split(",") if one.strip() != ""]


class Signal(Transport):
	name = "signal"
	message = True

	def __init__(self, web: Web) -> None:
		self.web = web

	def label(self) -> str:
		return "Signal"

	def attempt(self, destination: Destination, documents: Sequence[Rendered]) -> Outcome:
		"""Un message par destinataire, pour savoir qui l'a reçu : un refusé n'est pas un échec tant qu'un autre l'a, une
		nouvelle tentative le lui renverrait."""
		recipients = recipients_of(destination)
		if recipients == []:
			return Outcome(success=False, reason=t("no recipient"))
		message = compose(documents)
		if message.empty():
			return Outcome(success=True, reason=t("nothing to send, the documents are empty"))
		value = {
			"message": message.text,
			"number": destination.option(NUMBER, "").replace(" ", ""),
			"base64_attachments": _attachments(message),
		}
		url = f"{(destination.url.strip().rstrip('/')) or (GATEWAY)}/v2/send"
		reached = 0
		refused = []
		for recipient in recipients:
			outcome = ask(self.web, url, {}, {**value, "recipients": [recipient]})
			if outcome.success:
				reached += 1
			else:
				refused.append(f"{recipient}: {' '.join(outcome.reason.split())}")
		if reached == 0:
			return Outcome(success=False, reason="; ".join(refused))
		reason = "; ".join([t("sent to {count} recipient(s)").format(count=reached), *refused])
		return Outcome(success=True, reason=reason)

	def panel(self, editor: "Editor") -> "Panel":
		from machincast_push.api_panel import Field, FormPanel

		fields = (
			Field(NUMBER, t("Number that sends"), hint="+33639981234"),
			Field(RECIPIENTS, t("Recipients"), hint=t("numbers or groups, separated by commas")),
		)
		note = t(
			"The messages go through a gateway, signal-cli-rest-api, that the administrator installs; the address is its"
			" own."
		)
		return FormPanel(editor, self.name, fields, address_hint=GATEWAY, note=note)


def _attachments(message: Message) -> list[str]:
	"""Les images et les autres fichiers, chacun avec son type et son nom, comme la passerelle les attend."""
	images = [_attachment(image.filename, image.content_type, image.content) for image in message.images]
	others = [_attachment(other.filename, other.content_type, other.content) for other in message.attachments]
	return images + others


def _attachment(filename: str, content_type: str, content: bytes) -> str:
	kind = (content_type.partition(";")[0].strip()) or ("application/octet-stream")
	return f"data:{kind};filename={filename};base64,{base64.b64encode(content).decode()}"
