"""Les modes d'envoi qui déposent des fichiers (https://github.com/dascritch/machincast/issues/1152) : dans un répertoire, sur
un serveur, dans un stockage. Deposit est leur base, comme machincast_push.messages.Social celle des réseaux sociaux."""

from collections.abc import Sequence
from pathlib import Path

from machincast.protection import is_sound_file
from machincast_push.model import Destination, plain_name
from machincast_push.rendering import Rendered
from machincast_push.texts import t
from machincast_push.transport import Outcome, Transport


class Refused(Exception):
	"""Un dépôt qui n'a pas eu lieu, et pourquoi."""


class Deposit(Transport):
	"""Un mode qui dépose chaque document sous son nom, à la place du précédent. Celui qui en hérite dit comment (place) ;
	un nom qui sortirait du répertoire est refusé avant lui, et un sonore dès la publication."""

	def place(self, destination: Destination, documents: Sequence[Rendered]) -> str:
		"""Dépose ces documents, et dit où ; lève Refused, ou ValueError pour une adresse mal écrite."""
		raise NotImplementedError

	def attempt(self, destination: Destination, documents: Sequence[Rendered]) -> Outcome:
		for document in documents:
			if not plain_name(document.filename):
				return Outcome(success=False, reason=t("invalid file name: {name}").format(name=document.filename))
		try:
			return Outcome(success=True, reason=self.place(destination, documents))
		except (Refused, ValueError) as error:
			return Outcome(success=False, reason=str(error))

	def refusal(self, destination: Destination, filename: str) -> str:
		if is_sound_file(Path(filename)):
			return t("MachinCast never writes a sound file: {name}").format(name=filename)
		return ""
