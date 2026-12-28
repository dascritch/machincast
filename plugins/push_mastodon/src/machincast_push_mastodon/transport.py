"""Le mode d'envoi « mastodon » du plugin « push » (https://github.com/dascritch/machincast/issues/685), par l'API de Mastodon,
que d'autres serveurs du Fediverse comprennent aussi (https://docs.joinmastodon.org/methods/statuses/)."""

import hashlib
import secrets
from typing import TYPE_CHECKING

from machincast_push.api import Destination, File, Message, Refused, Social, Web, accepted, ask, shortened

from machincast_push_mastodon.texts import t

if TYPE_CHECKING:
	from machincast_push.api_panel import Editor, Panel

TOKEN, VISIBILITY = "token", "visibility"
PUBLIC, UNLISTED, FOLLOWERS = "public", "unlisted", "private"
DEFAULT_GAP = 30
DEFAULT_LONGEST = 500
"""Caractères d'un message, au plus, sur un serveur qui ne dit pas sa limite."""
MOST_IMAGES = 4


class Mastodon(Social):
	name = "mastodon"

	def __init__(self, web: Web) -> None:
		super().__init__()
		self.web = web

	def label(self) -> str:
		return "Mastodon"

	def check(self, destination: Destination) -> str:
		server = _server(destination)
		account = ask(self.web, f"{server}/api/v1/accounts/verify_credentials", _authorization(destination))
		return t("account @{name}, on {server}").format(name=account.get("acct", ""), server=server)

	def _longest(self, server: str) -> int:
		"""La limite du serveur ; un serveur qui ne parle pas de la même façon a celle de presque tous."""
		try:
			return int(ask(self.web, f"{server}/api/v2/instance", {})["configuration"]["statuses"]["max_characters"])
		except (Refused, LookupError, TypeError):
			return DEFAULT_LONGEST

	def publish(self, destination: Destination, message: Message) -> None:
		server, headers = _server(destination), _authorization(destination)
		text = shortened(message.text, self._longest(server))
		status = {
			"status": text,
			"media_ids": [self._upload(server, headers, image) for image in message.images[:MOST_IMAGES]],
			"visibility": destination.option(VISIBILITY, PUBLIC),
		}
		# Le serveur reconnaît pendant une heure un message qu'il a déjà : une réponse perdue ne le publie pas deux fois.
		key = hashlib.sha256(f"{destination.name}\n{text}".encode()).hexdigest()
		ask(self.web, f"{server}/api/v1/statuses", {"Idempotency-Key": key, **headers}, status)

	def _upload(self, server: str, headers: dict[str, str], image: File) -> str:
		boundary = secrets.token_hex(16)
		parts = [
			f'--{boundary}\r\nContent-Disposition: form-data; name="description"\r\n\r\n{image.description}\r\n'.encode(),
			f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{image.filename}"\r\n'.encode(),
			f"Content-Type: {image.content_type}\r\n\r\n".encode(),
			image.content,
			f"\r\n--{boundary}--\r\n".encode(),
		]
		kind = {"Content-Type": f"multipart/form-data; boundary={boundary}"}
		return str(accepted(self.web(f"{server}/api/v2/media", b"".join(parts), {**kind, **headers})).get("id", ""))

	def panel(self, editor: "Editor") -> "Panel":
		from machincast_push.api_panel import Field, FormPanel, gap_field

		visibilities = (
			(PUBLIC, t("Public")),
			(UNLISTED, t("Quiet public, out of the timelines")),
			(FOLLOWERS, t("Followers only")),
		)
		fields = (
			Field(TOKEN, t("Access token"), secret=True),
			Field(VISIBILITY, t("Visibility"), PUBLIC, choices=visibilities),
			gap_field(DEFAULT_GAP),
		)
		note = t(
			"The address is that of the server of the account. The token is created there, Preferences, Development, New"
			" application, with the scopes write:statuses, write:media and read:accounts."
		)
		return FormPanel(editor, self.name, fields, address_hint="https://mastodon.example", note=note)


def _server(destination: Destination) -> str:
	return destination.url.strip().rstrip("/")


def _authorization(destination: Destination) -> dict[str, str]:
	return {"Authorization": f"Bearer {destination.hidden(TOKEN)}"}
