"""Le mode d'envoi « s3 » du plugin « push » (https://github.com/dascritch/machincast/issues/682) : chaque document est un objet,
sous l'adresse de la destination, qui dit le point d'accès, le bucket et le préfixe : « https://s3.fr-par.scw.cloud/ma-radio/
antenne », ou « https://ma-radio.s3.eu-west-3.amazonaws.com/antenne »."""

import re
from collections.abc import Sequence
from typing import TYPE_CHECKING
from urllib.parse import urlsplit

from machincast_push.api import Deposit, Destination, Outcome, Refused, Rendered, Web

from machincast.clock import Clock
from machincast_push_s3 import signature
from machincast_push_s3.texts import t

if TYPE_CHECKING:
	from machincast_push.api_panel import Editor, Panel

REGION, IDENTIFIER, PUBLIC = "region", "access_key", "public"
SECRET = "secret_key"
DEFAULT_REGION = "us-east-1"
"""Celle qu'attend un serveur S3 qui n'a pas de régions, comme MinIO."""
EXAMPLE = "https://s3.eu-west-3.amazonaws.com/ma-radio/antenne"
CODE = re.compile(rb"<Code>([^<]+)</Code>")
"""Le nom d'une erreur, dans le XML d'un refus."""


class S3(Deposit):
	name = "s3"

	def __init__(self, web: Web, clock: Clock) -> None:
		self.web = web
		self.clock = clock

	def label(self) -> str:
		return t("S3 storage")

	def place(self, destination: Destination, documents: Sequence[Rendered]) -> str:
		address = urlsplit(destination.url)
		if (address.scheme not in ("https", "http")) or (address.netloc == ""):
			raise Refused(
				t("not the address of a storage, {example}: {url}").format(example=EXAMPLE, url=destination.url)
			)
		for document in documents:
			outcome = self._put(destination, document)
			if not outcome.success:
				raise Refused(f"{document.filename}: {_explained(outcome)}")
		return t("placed in {url}").format(url=destination.url)

	def _put(self, destination: Destination, document: Rendered) -> Outcome:
		address = urlsplit(destination.url)
		path = signature.encoded(f"{address.path.rstrip('/')}/{document.filename}")
		url = f"{address.scheme}://{address.netloc}{path}"
		headers = {"Content-Type": document.content_type}
		if destination.option(PUBLIC, default=False):
			headers["x-amz-acl"] = "public-read"
		key = signature.Key(
			destination.option(IDENTIFIER, ""), destination.hidden(SECRET), destination.option(REGION, DEFAULT_REGION)
		)
		signed = signature.signed(key, "PUT", url, headers, document.content, self.clock.now())
		return self.web(url, document.content, signed, "PUT")

	def panel(self, editor: "Editor") -> "Panel":
		from machincast_push.api_panel import Field, FormPanel

		fields = (
			Field(REGION, t("Region"), DEFAULT_REGION),
			Field(IDENTIFIER, t("Access key")),
			Field(SECRET, t("Secret key"), secret=True),
			Field(PUBLIC, t("Readable by everyone"), default=False),
		)
		return FormPanel(editor, self.name, fields, address_hint=EXAMPLE)


def _explained(outcome: Outcome) -> str:
	"""La raison d'un refus, avec le nom que lui donne le stockage : « HTTP 403, SignatureDoesNotMatch »."""
	found = CODE.search(outcome.body)
	if found is None:
		return outcome.reason
	return f"{outcome.reason}, {found[1].decode(errors='replace')}"
