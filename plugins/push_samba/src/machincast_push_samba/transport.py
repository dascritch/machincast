"""Le mode d'envoi « samba » du plugin « push » (https://github.com/dascritch/machincast/issues/680).

L'adresse d'une destination est « smb://serveur/partage/répertoire », ou, comme Windows l'écrit,
« \\\\serveur\\partage\\répertoire ».
"""

from collections.abc import Sequence
from typing import TYPE_CHECKING
from urllib.parse import unquote, urlsplit

from machincast_push.api import Deposit, Destination, Rendered

from machincast_push_samba.share import Place, Share
from machincast_push_samba.texts import t

if TYPE_CHECKING:
	from machincast_push.api_panel import Editor, Panel

USERNAME, DOMAIN, PASSWORD = "username", "domain", "password"
EXAMPLE = "smb://serveur/partage/antenne"
WINDOWS = "\\\\"


def place_of(destination: Destination) -> Place:
	"""Le répertoire que règle la destination ; ValueError si son adresse n'en est pas une."""
	url = destination.url
	if url.startswith(WINDOWS):
		url = "smb:" + url.replace("\\", "/")
	address = urlsplit(url)
	parts = [unquote(part) for part in address.path.split("/") if part != ""]
	if (address.scheme != "smb") or (address.hostname is None) or (parts == []):
		raise ValueError(t("not the address of a share, {example}: {url}").format(example=EXAMPLE, url=destination.url))
	return Place(
		host=address.hostname,
		share=parts[0],
		directory=tuple(parts[1:]),
		port=(address.port) or (445),
		username=destination.option(USERNAME, ""),
		password=destination.hidden(PASSWORD),
		domain=destination.option(DOMAIN, ""),
	)


class Samba(Deposit):
	name = "samba"

	def __init__(self, share: Share) -> None:
		self.share = share

	def label(self) -> str:
		return t("Windows or Samba share")

	def place(self, destination: Destination, documents: Sequence[Rendered]) -> str:
		place = place_of(destination)
		self.share.deposit(place, {document.filename: document.content for document in documents})
		return t("placed in {path}").format(path=place.path())

	def panel(self, editor: "Editor") -> "Panel":
		from machincast_push.api_panel import Field, FormPanel

		fields = (
			Field(USERNAME, t("Username")),
			Field(PASSWORD, t("Password"), secret=True),
			Field(DOMAIN, t("Domain"), hint=t("empty without a Windows domain")),
		)
		return FormPanel(editor, self.name, fields, address_hint=EXAMPLE)
