"""Le mode d'envoi « mastodon » du plugin « push » (https://github.com/dascritch/machincast/issues/685), par l'API de Mastodon,
que d'autres serveurs du Fediverse comprennent aussi (https://docs.joinmastodon.org/methods/statuses/)."""

import hashlib
import secrets
from typing import TYPE_CHECKING

from machincast_push.api import Destination, Image, Message, Outcome, Social, Web, answered, ask, explained, shortened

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
		self.longest: dict[str, int] = {}
		"""La limite de chaque serveur, qui ne change pas d'un message à l'autre."""

	def label(self) -> str:
		return "Mastodon"

	def check(self, destination: Destination) -> Outcome:
		url = f"{_server(destination)}/api/v1/accounts/verify_credentials"
		outcome = ask(self.web, url, _authorization(destination))
		if not outcome.success:
			return outcome
		name = answered(outcome).get("acct", "")
		return Outcome(
			success=True, reason=t("account @{name}, on {server}").format(name=name, server=_server(destination))
		)

	def _longest(self, server: str) -> int:
		if server not in self.longest:
			outcome = ask(self.web, f"{server}/api/v2/instance", {})
			if not outcome.success:
				return DEFAULT_LONGEST
			configuration = answered(outcome).get("configuration", {})
			self.longest[server] = int(configuration.get("statuses", {}).get("max_characters", DEFAULT_LONGEST))
		return self.longest[server]

	def publish(self, destination: Destination, message: Message) -> Outcome:
		server, headers = _server(destination), _authorization(destination)
		text = shortened(message.text, self._longest(server))
		media = []
		for image in message.images[:MOST_IMAGES]:
			uploaded = self._upload(server, headers, image)
			if not uploaded.success:
				return uploaded
			media.append(str(answered(uploaded).get("id", "")))
		status = {"status": text, "media_ids": media, "visibility": destination.option(VISIBILITY, PUBLIC)}
		# Le serveur reconnaît pendant une heure un message qu'il a déjà : une réponse perdue ne le publie pas deux fois.
		key = hashlib.sha256(f"{destination.name}\n{text}".encode()).hexdigest()
		return ask(self.web, f"{server}/api/v1/statuses", {"Idempotency-Key": key, **headers}, status)

	def _upload(self, server: str, headers: dict[str, str], image: Image) -> Outcome:
		boundary = secrets.token_hex(16)
		parts = [
			f'--{boundary}\r\nContent-Disposition: form-data; name="description"\r\n\r\n{image.description}\r\n'.encode(),
			f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{image.filename}"\r\n'.encode(),
			f"Content-Type: {image.content_type}\r\n\r\n".encode(),
			image.content,
			f"\r\n--{boundary}--\r\n".encode(),
		]
		kind = {"Content-Type": f"multipart/form-data; boundary={boundary}"}
		return explained(self.web(f"{server}/api/v2/media", b"".join(parts), {**kind, **headers}))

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
