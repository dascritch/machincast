"""Le mode d'envoi « sftp » du plugin « push » (https://github.com/dascritch/machincast/issues/679).

L'adresse d'une destination est « sftp://serveur:port/répertoire » ; « /~/dépôt » est relatif au répertoire du compte. Rien
n'est envoyé à un serveur dont l'empreinte n'est pas enregistrée : l'essai la donne, à comparer avec celle du partenaire.
"""

from collections.abc import Sequence
from typing import TYPE_CHECKING
from urllib.parse import unquote, urlsplit

from machincast_push.api import Deposit, Destination, Refused, Rendered

from machincast_push_sftp.server import Account, Server, UnknownServer
from machincast_push_sftp.texts import t

if TYPE_CHECKING:
	from machincast_push.api_panel import Editor, Panel

USERNAME, FINGERPRINT, PUBLIC_KEY = "username", "fingerprint", "public_key"
PASSWORD, PRIVATE_KEY = "password", "private_key"
EXAMPLE = "sftp://sftp.partenaire.example/antenne"


def account_of(destination: Destination) -> Account:
	"""Le compte que règle la destination ; ValueError si son adresse n'en est pas une."""
	address = urlsplit(destination.url)
	if (address.scheme != "sftp") or (address.hostname is None):
		raise ValueError(t("not an SFTP address, {example}: {url}").format(example=EXAMPLE, url=destination.url))
	directory = (unquote(address.path)) or (".")
	if (directory == "/~") or (directory.startswith("/~/")):
		directory = (directory.removeprefix("/~").strip("/")) or (".")
	return Account(
		host=address.hostname,
		port=(address.port) or (22),
		username=destination.option(USERNAME, ""),
		directory=directory,
		password=destination.hidden(PASSWORD),
		private_key=destination.hidden(PRIVATE_KEY),
		fingerprint=destination.option(FINGERPRINT, ""),
	)


class Sftp(Deposit):
	name = "sftp"

	def __init__(self, server: Server) -> None:
		self.server = server

	def label(self) -> str:
		return t("SFTP")

	def place(self, destination: Destination, documents: Sequence[Rendered]) -> str:
		account = account_of(destination)
		try:
			self.server.deposit(account, {document.filename: document.content for document in documents})
		except UnknownServer as error:
			raise Refused(_unknown(account, error.fingerprint)) from error
		return t("placed in {directory}, on {host}").format(directory=account.directory, host=account.host)

	def panel(self, editor: "Editor") -> "Panel":
		from machincast_push_sftp.panel import SftpPanel

		return SftpPanel(editor)


def _unknown(account: Account, shown: str) -> str:
	if account.fingerprint == "":
		return t(
			"{host} shows the fingerprint {fingerprint}: check it with your partner, then paste it in “Fingerprint of the"
			" server”"
		).format(host=account.host, fingerprint=shown)
	return t(
		"{host} shows another fingerprint, {fingerprint}: nothing is sent; ask your partner whether the server changed"
	).format(host=account.host, fingerprint=shown)
