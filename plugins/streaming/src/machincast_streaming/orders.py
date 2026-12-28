"""Les tests que la fiche d'une destination ordonne à Machin cast, et ce qu'il en fait
(https://github.com/dascritch/machincast/issues/1157).

La fiche n'ouvre aucune source : elle commande un test de la destination telle qu'elle la montre, même pas encore
enregistrée ; Machin cast le fait, et répond. Ce que dit un test vaut donc pour la diffusion : même programme, même
compte, même réseau.

- CONNECTION : une source ouverte sur le relais, sans rien envoyer, puis fermée.
- BROADCAST : un blanc et un titre, vérifiés à l'écoute (machincast_streaming.broadcast_test) ; si le flux est déjà
  ouvert, rien n'est envoyé, et la réponse le dit.

Un ordre et sa réponse sont des objets JSON. Un mot de passe enregistré n'y passe jamais : Machin cast le lit lui-même.
"""

import json
from collections.abc import Mapping
from dataclasses import dataclass, replace
from typing import Any

from machincast.plugins.repository import Opener, Unreachable
from machincast.shared.parameters import Parameter, WrongSecretKey
from machincast_streaming import broadcast_test, icecast
from machincast_streaming.destinations import SCOPE, Destination, destination_from
from machincast_streaming.encoding import EncodingFailed
from machincast_streaming.streams_repository import StreamsRepository
from machincast_streaming.texts import t

CONNECTION, BROADCAST = "connection", "broadcast"


def trial(kind: str, destination: Destination, stored: str | None) -> dict[str, Any]:
	"""Tester cette destination, telle que la fiche la montre : le mot de passe tout juste tapé passe avec l'ordre ; vide,
	Machin cast lit celui de la destination enregistrée sous le nom stored."""
	return {
		"order": kind,
		"name": destination.name,
		"public": destination.public(),
		"password": destination.password,
		"stored": stored,
	}


def answer(error: str = "", *, listening: bool = False) -> dict[str, Any]:
	"""Ce qu'a donné un test : l'erreur, vide s'il a réussi, et si le flux était déjà ouvert à l'écoute."""
	return {"error": error, "listening": listening}


def explained(refused: icecast.Refused) -> str:
	"""L'erreur du relais, et ce qu'elle veut dire le plus souvent."""
	message = str(refused)
	if refused.status == 401:
		return message + "\n" + t("Check the account and the password of the source.")
	if refused.status in (403, 409):
		return (
			message
			+ "\n"
			+ t("The mount may already be taken, by MachinCast itself if the destination is active and on air.")
		)
	if refused.status == 404:
		return message + "\n" + t("Check the mount, after the relay in the address.")
	return message


@dataclass(frozen=True)
class Orders:
	"""Les tests, faits dans Machin cast."""

	open_streams: Opener[StreamsRepository]
	key: str | None
	"""La clé des secrets."""
	public_text: str
	"""Le nom public d'un flux qui n'en a pas."""

	def follow(self, data: Mapping[str, Any]) -> dict[str, Any]:
		order = json.loads(data["content"])
		try:
			return self._try(order["order"], self._destination(order))
		except icecast.Refused as refused:
			return answer(explained(refused))
		except (EncodingFailed, Unreachable, WrongSecretKey) as error:
			return answer(str(error))

	def _destination(self, order: Mapping[str, Any]) -> Destination:
		"""La destination de l'ordre ; sans mot de passe tapé, avec celui qui est enregistré."""
		destination = replace(
			destination_from(Parameter(SCOPE, order["name"], order["public"], {})), password=order["password"]
		)
		if (destination.password != "") or (order["stored"] is None):
			return destination
		with self.open_streams() as repository:
			return replace(destination, password=repository.password(order["stored"], self.key))

	def _try(self, kind: str, destination: Destination) -> dict[str, Any]:
		stream_name = (destination.stream_name) or (self.public_text)
		if kind == CONNECTION:
			icecast.trial(destination, stream_name)
			return answer()
		if broadcast_test.active(destination):
			return answer(listening=True)
		broadcast_test.run(destination, stream_name)
		return answer()
