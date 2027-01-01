"""Le mode d'envoi « slack » du plugin « push » (https://github.com/dascritch/machincast/issues/395), par un webhook entrant
(https://docs.slack.dev/messaging/sending-messages-using-incoming-webhooks/).

Un webhook écrit dans un seul canal, celui choisi à sa création, et rien d'autre ne l'identifie que son adresse : c'est donc
un secret, chiffré en base, qui ne se répète dans aucun message. D'autres messageries d'équipe, comme Mattermost, ont des
webhooks qui parlent de même.
"""

import html
import json
import re
from collections.abc import Sequence
from typing import TYPE_CHECKING

from machincast_push.api import (
	Destination,
	Message,
	Messenger,
	Outcome,
	Refused,
	Rendered,
	Web,
	shortened,
	suffix,
)

from machincast_push_slack.texts import t

if TYPE_CHECKING:
	from machincast_push.api_panel import Editor, Panel

WEBHOOK = "webhook"
TEXT = ".txt"
ADDRESS = re.compile(r"https?://[!-.0-~]+/[!-~]+")
WORD = re.compile(r"\w{1,60}")
"""Ce que Slack répond d'un refus ; une page, d'un relais par exemple, n'en est pas un."""
LONGEST = 40_000
"""Caractères d'un message, au plus : Slack coupe au-delà."""
GONE = "this webhook no longer exists: create another one"
EXPLAINED = {
	"no_service": GONE,
	"no_active_hooks": GONE,
	"channel_is_archived": "the channel is archived",
	"action_prohibited": "an administrator of Slack forbids it",
	"no_text": "only a text goes to Slack, in .txt",
}
"""Ce que veut dire un refus, par le mot que Slack répond ; un autre mot se montre tel quel."""


class Slack(Messenger):
	name = "slack"

	def __init__(self, web: Web) -> None:
		self.web = web

	def label(self) -> str:
		return "Slack"

	def send(self, destination: Destination, message: Message) -> str:
		address = destination.hidden(WEBHOOK)
		if ADDRESS.fullmatch(address) is None:
			raise Refused(t("give the address of the webhook, https://hooks.slack.com/services/…"))
		# Sans mise en forme, un nom de fichier garde ses « _ » ; en entités, un texte ne mentionne personne.
		value = {"text": html.escape(shortened(message.text, LONGEST), quote=False), "mrkdwn": False}
		outcome = self.web(address, json.dumps(value).encode(), {"Content-Type": "application/json"})
		answer = outcome.body.decode(errors="replace").strip()
		if (outcome.success) and (answer == "ok"):
			return t("a message in the channel of the webhook")
		raise Refused(_refusal(outcome, answer))

	def trial(self, destination: Destination, documents: Sequence[Rendered]) -> Outcome:
		"""Le document de « Tester la destination » n'est pas un texte : une phrase part à sa place."""
		texts = [one for one in documents if suffix(one.filename) == TEXT]
		phrase = t("A trial from MachinCast: its messages will come in this channel.")
		return self.attempt(destination, (texts) or [Rendered("trial.txt", "text/plain", phrase.encode())])

	def refusal(self, destination: Destination, filename: str) -> str:
		if suffix(filename) == TEXT:
			return ""
		return t("“{destination}” only sends texts, in .txt: {name}").format(
			destination=destination.display(), name=filename
		)

	def panel(self, editor: "Editor") -> "Panel":
		from machincast_push.api_panel import Field, FormPanel

		field = Field(WEBHOOK, t("Address of the webhook"), hint="https://hooks.slack.com/services/…", secret=True)
		note = t(
			"The webhook is created in Slack, api.slack.com/apps, Incoming Webhooks: it writes in one channel. Its address"
			" is a secret: whoever has it writes there."
		)
		return FormPanel(editor, self.name, (field,), note=note)


def _refusal(outcome: Outcome, answer: str) -> str:
	"""Pourquoi le message n'est pas dans le canal, sans la raison de l'envoi HTTP : une redirection y montre la nouvelle
	adresse, qui a le même secret."""
	if outcome.success:
		return t("this address does not answer as a webhook")
	if outcome.status is None:
		return outcome.reason
	if WORD.fullmatch(answer) is None:
		return f"HTTP {outcome.status}"
	return f"HTTP {outcome.status}, {t(EXPLAINED.get(answer, answer))}"
