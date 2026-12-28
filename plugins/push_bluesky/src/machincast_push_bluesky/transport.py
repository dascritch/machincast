"""Le mode d'envoi « bluesky » du plugin « push » (https://github.com/dascritch/machincast/issues/684) : chaque message ouvre une
session avec le mot de passe d'application du compte, y dépose ses images, puis se publie."""

from typing import TYPE_CHECKING, Any

from machincast_push.api import Destination, File, Message, Social, Web, accepted, ask, shortened

from machincast.clock import Clock
from machincast_push_bluesky import record
from machincast_push_bluesky.texts import t

if TYPE_CHECKING:
	from machincast_push.api_panel import Editor, Panel

SERVER = "https://bsky.social"
"""Le serveur d'une destination sans adresse : celui de presque tous les comptes."""
HANDLE, PASSWORD = "handle", "password"
DEFAULT_GAP = 30


class Bluesky(Social):
	name = "bluesky"

	def __init__(self, web: Web, clock: Clock) -> None:
		super().__init__()
		self.web = web
		self.date = clock

	def label(self) -> str:
		return "Bluesky"

	def _open(self, destination: Destination) -> dict[str, Any]:
		"""Une session, avec l'identifiant du compte, « did », et son jeton, « accessJwt »."""
		account = {
			"identifier": destination.option(HANDLE, "").removeprefix("@"),
			"password": destination.hidden(PASSWORD),
		}
		return ask(self.web, _method(destination, "com.atproto.server.createSession"), {}, account)

	def check(self, destination: Destination) -> str:
		return t("account @{handle}").format(handle=self._open(destination).get("handle", ""))

	def publish(self, destination: Destination, message: Message) -> None:
		session = self._open(destination)
		headers = {"Authorization": f"Bearer {session.get('accessJwt', '')}"}
		images = [
			(self._upload(destination, headers, image), image.description)
			for image in message.images[: record.MOST_IMAGES]
		]
		post = {
			"repo": session.get("did", ""),
			"collection": record.COLLECTION,
			"record": record.record(shortened(message.text, record.LONGEST), images, self.date.now()),
		}
		ask(self.web, _method(destination, "com.atproto.repo.createRecord"), headers, post)

	def _upload(self, destination: Destination, headers: dict[str, str], image: File) -> dict[str, Any]:
		"""Dépose l'image ; Bluesky refuse le message, et rien ne se publie, si elle est trop lourde."""
		url = _method(destination, "com.atproto.repo.uploadBlob")
		uploaded = accepted(self.web(url, image.content, {"Content-Type": image.content_type, **headers}))
		found: dict[str, Any] = uploaded.get("blob", {})
		return found

	def panel(self, editor: "Editor") -> "Panel":
		from machincast_push.api_panel import Field, FormPanel, gap_field

		fields = (
			Field(HANDLE, t("Account"), hint="radio.bsky.social"),
			Field(PASSWORD, t("App password"), secret=True, hint="xxxx-xxxx-xxxx-xxxx"),
			gap_field(DEFAULT_GAP),
		)
		note = t(
			"Each message is public. The app password is created in Bluesky, Settings, Privacy and security: never give"
			" the password of the account."
		)
		return FormPanel(editor, self.name, fields, address_hint=SERVER, note=note)


def _method(destination: Destination, name: str) -> str:
	server = (destination.url.strip().rstrip("/")) or (SERVER)
	return f"{server}/xrpc/{name}"
