"""Les modes d'envoi qui déposent des fichiers (https://github.com/dascritch/machincast/issues/1152) : dans un répertoire, sur
un serveur, dans un stockage. Deposit est leur base, comme machincast_push.messages.Messenger celle des messages."""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote, urlsplit

from machincast.protection import is_sound_file
from machincast_push.model import Destination, plain_name
from machincast_push.rendering import Rendered
from machincast_push.texts import t
from machincast_push.transport import Outcome, Refused, Transport, outcome_of


class Deposit(Transport):
	"""Un mode qui dépose chaque document sous son nom, à la place du précédent. Celui qui en hérite dit comment (place) ;
	un nom qui sortirait du répertoire est refusé avant lui, et un sonore dès la publication."""

	def place(self, destination: Destination, documents: Sequence[Rendered]) -> str:
		"""Dépose ces documents, et dit où ; lève Refused."""
		raise NotImplementedError

	def attempt(self, destination: Destination, documents: Sequence[Rendered]) -> Outcome:
		for document in documents:
			if not plain_name(document.filename):
				return Outcome(success=False, reason=t("invalid file name: {name}").format(name=document.filename))
		return outcome_of(lambda: self.place(destination, documents))

	def refusal(self, destination: Destination, filename: str) -> str:
		if is_sound_file(Path(filename)):
			return t("MachinCast never writes a sound file: {name}").format(name=filename)
		return ""


@dataclass(frozen=True)
class Address:
	"""Un serveur, et un chemin dessus."""

	host: str
	port: int
	path: str


def address_of(url: str, example: str, port: int) -> Address:
	"""Ce que dit cette adresse, qui commence comme l'exemple ; lève Refused si ce n'en est pas une."""
	found = urlsplit(url)
	if (found.scheme != urlsplit(example).scheme) or (found.hostname is None):
		raise Refused(t("not an address like {example}: {url}").format(example=example, url=url))
	return Address(found.hostname, (found.port) or (port), unquote(found.path))
