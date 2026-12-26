"""Le mode d'envoi « implant » du plugin « push » : tous les documents d'une publication dans une seule demande, signée,
à un script PHP posé sur le site (https://github.com/dascritch/machincast/issues/665)."""

import time
from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from machincast_push.http_transport import post
from machincast_push.model import Destination, text
from machincast_push.rendering import Rendered
from machincast_push.transport import Outcome, Transport

from machincast_php_implant import implant
from machincast_php_implant.texts import t

if TYPE_CHECKING:
	from machincast_push.panel import Editor, Panel

PRIVATE_KEY, IMPLANT_TOKEN = "private_key", "implant_token"
"""Les secrets d'une destination : la clé privée Ed25519 de son implant, et son jeton."""


@dataclass(frozen=True)
class Generated:
	"""L'implant généré pour une destination, tel que ses réglages le gardent ; sans nom, aucun."""

	name: str
	"""Le nom du script."""
	public_key: str
	"""Sa clé publique Ed25519, en base64, que le script embarque."""
	version: int
	"""implant.FIRST_VERSION pour un implant d'avant qu'elle ne soit gardée
	(https://github.com/dascritch/machincast/issues/781)."""

	def outdated(self) -> bool:
		"""Il est plus ancien que celui que le plugin génère : à regénérer, puis à remplacer sur le serveur."""
		return (self.name != "") and (self.version < implant.VERSION)

	def public(self) -> dict[str, Any]:
		"""Tel qu'il s'enregistre dans les réglages de la destination."""
		return {"implant": self.name, "public_key": self.public_key, "implant_version": self.version}


def generated(destination: Destination) -> Generated:
	settings = destination.settings
	version = settings.get("implant_version")
	if (not isinstance(version, int)) or (version < implant.FIRST_VERSION):
		version = implant.FIRST_VERSION
	return Generated(text(settings.get("implant"), ""), text(settings.get("public_key"), ""), version)


class ImplantTransport(Transport):
	name = "implant"

	def label(self) -> str:
		return t("PHP implant")

	def attempt(self, destination: Destination, documents: Sequence[Rendered]) -> Outcome:
		"""Une seule demande, à l'adresse du script, son jeton en argument, signée de la clé privée de la destination."""
		private_key = destination.secret(PRIVATE_KEY)
		token = destination.secret(IMPLANT_TOKEN)
		if (private_key == "") or (not implant.TOKEN.match(token)):
			return Outcome(success=False, reason="no implant generated for this destination")
		files = {}
		for document in documents:
			if not implant.FILE_NAME.match(document.filename):
				return Outcome(success=False, reason=f"invalid file name: {document.filename}")
			files[document.filename] = document.content
		body = implant.payload(files)
		return post(f"{destination.url}?{token}", body, implant.signed_headers(private_key, int(time.time()), body))

	def panel(self, editor: "Editor") -> "Panel":
		from machincast_php_implant.panel import ImplantPanel

		return ImplantPanel(editor)

	def refusal(self, destination: Destination, filename: str) -> str:
		if implant.FILE_NAME.match(filename):
			return ""
		return t(
			"The PHP implant of “{destination}” takes file names of 4 to 16 letters, digits or _, and the"
			" extension xml, json, html, svg, csv, jpg or ics: {name}"
		).format(destination=destination.display(), name=filename)

	def advice(self, destination: Destination, outcome: Outcome) -> str:
		"""La version que donne l'implant posé sur le serveur, et de le remplacer s'il est plus ancien que celui du plugin ; à
		une adresse introuvable, de la finir par le nom du script."""
		if outcome.success:
			return _version_text(outcome.answer.get(implant.VERSION_HEADER.lower(), ""))
		script = generated(destination).name
		if (outcome.status != 404) or (destination.url.endswith(script)):
			return ""
		return " " + t("The address must end with the name of the script: {name}").format(name=script)

	def notice(self, destinations: Sequence[Destination]) -> str:
		names = []
		for destination in destinations:
			if generated(destination).outdated():
				names.append(destination.display())
		if names == []:
			return ""
		return t("PHP implant to generate again: {destinations}").format(destinations=", ".join(names))


def _version_text(answered: str) -> str:
	"""Un implant qui ne donne pas sa version est de la première (https://github.com/dascritch/machincast/issues/781)."""
	found = implant.FIRST_VERSION
	if answered.strip().isdigit():
		found = int(answered)
	if found < implant.VERSION:
		return " " + t(
			"The PHP implant on the server is version {found}, and the plugin is at version {current}: generate it"
			" again, then replace it on the web server."
		).format(found=found, current=implant.VERSION)
	return ", " + t("PHP implant version {version}").format(version=found)
