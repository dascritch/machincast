"""Le mode d'envoi « samba » du plugin « push » (https://github.com/dascritch/machincast/issues/680).

L'adresse d'une destination est « smb://serveur/partage/répertoire », ou, comme Windows l'écrit,
« \\\\serveur\\partage\\répertoire ».
"""

import re
from collections.abc import Sequence
from typing import TYPE_CHECKING

from machincast_push.api import Deposit, Destination, Refused, Rendered, address_of

from machincast_push_samba.share import Place, Share
from machincast_push_samba.texts import t

if TYPE_CHECKING:
	from machincast_push.api_panel import Editor, Panel

USERNAME, DOMAIN, PASSWORD = "username", "domain", "password"
EXAMPLE = "smb://serveur/partage/antenne"


def place_of(destination: Destination) -> Place:
	"""Le répertoire que règle la destination ; lève Refused si son adresse n'en est pas une."""
	# Windows l'écrit avec des barres à l'envers, et sans « smb: ».
	url = re.sub("^//", "smb://", destination.url.replace("\\", "/"))
	address = address_of(url, EXAMPLE, port=445)
	share = address.path.strip("/").replace("/", "\\")
	if share == "":
		raise Refused(t("not the address of a share, {example}: {url}").format(example=EXAMPLE, url=destination.url))
	return Place(
		host=address.host,
		path=f"\\\\{address.host}\\{share}",
		port=address.port,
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
		return t("placed in {path}").format(path=place.path)

	def panel(self, editor: "Editor") -> "Panel":
		from machincast_push.api_panel import Field, FormPanel

		fields = (
			Field(USERNAME, t("Username")),
			Field(PASSWORD, t("Password"), secret=True),
			Field(DOMAIN, t("Domain"), hint=t("empty without a Windows domain")),
		)
		return FormPanel(editor, self.name, fields, address_hint=EXAMPLE)
