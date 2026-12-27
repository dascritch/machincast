"""Ce que la fenêtre de « push » ordonne à Machin cast, et ce qu'il en fait (https://github.com/dascritch/machincast/issues/1153).

La fenêtre n'envoie rien : elle commande un essai ou un renvoi, tels qu'elle montre la destination ou la publication, même
pas encore enregistrées ; Machin cast rend les documents, les envoie, une seule tentative par destination, et répond. Ce
que dit un essai vaut donc pour les envois : même programme, même compte, mêmes droits.

- TRIAL : le document d'essai, à une destination (trial).
- SEND : les documents d'une publication, à chacune de ses destinations enregistrées (sending_order), rendus sur l'antenne
  d'exemple ou sur celle du moment.

Un ordre et sa réponse sont des objets JSON. Un secret enregistré n'y passe jamais : Machin cast le lit lui-même.
"""

import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from typing import Any

from machincast.plugins.repository import Unreachable
from machincast.shared.parameters import Parameter, WrongSecretKey, merged
from machincast_push import antenna, model, rendering, sending
from machincast_push.antenna import Antenna
from machincast_push.model import Destination, Publication
from machincast_push.pushing import Pusher, narrowed
from machincast_push.rendering import Rendered
from machincast_push.transports import Transports

type Ask = Callable[[Mapping[str, Any]], dict[str, Any]]
"""Donne un ordre à Machin cast, et rend sa réponse ; lève machincast.shared.cast_orders.NotDone."""

TRIAL, SEND = "trial", "send"


def trial(destination: Destination, secret_changes: Mapping[str, Any]) -> dict[str, Any]:
	"""Essayer cette destination, telle que la fenêtre la montre : les secrets tout juste tapés passent avec l'ordre, les
	autres ne sont lus que par Machin cast."""
	return {
		"order": TRIAL,
		"name": destination.name,
		"public": model.destination_public(destination),
		"secret": dict(secret_changes),
	}


def sending_order(publication: Publication, *, sample: bool) -> dict[str, Any]:
	"""Envoyer les documents de cette publication, sur l'antenne d'exemple ou sur celle du moment."""
	return {
		"order": SEND,
		"name": publication.name,
		"public": model.publication_public(publication),
		"sample": sample,
	}


@dataclass
class Orders:
	"""Les ordres, suivis dans Machin cast."""

	pusher: Pusher
	transports: Transports

	def follow(self, data: Mapping[str, Any]) -> dict[str, Any]:
		order = json.loads(data["content"])
		if order["order"] == TRIAL:
			return self._try(order)
		return self._send(order)

	def _stored(self, name: str) -> Destination | None:
		"""La destination enregistrée, avec ses secrets : lue au moment de lui envoyer."""
		with self.pusher.open_push() as repository:
			return repository.destination(name, self.pusher.key)

	def _try(self, order: Mapping[str, Any]) -> dict[str, Any]:
		secrets: Mapping[str, Any] = {}
		try:
			stored = self._stored(order["name"])
		except (Unreachable, WrongSecretKey) as error:
			return {"success": False, "reason": str(error), "advice": ""}
		if stored is not None:
			secrets = stored.secrets
		destination = model.destination_from(
			Parameter(model.DESTINATIONS, order["name"], order["public"], merged(secrets, order["secret"]))
		)
		transport = self.transports.of(destination)
		document = sending.trial_document(self.pusher.clock.now().isoformat())
		outcome = transport.attempt(destination, (document,))
		return {
			"success": outcome.success,
			"reason": outcome.reason,
			"advice": transport.advice(destination, outcome),
		}

	def _send(self, order: Mapping[str, Any]) -> dict[str, Any]:
		"""Ce qu'a répondu chaque destination, et le texte de chaque document ; ou pourquoi rien n'est parti."""
		publication = model.publication_from(Parameter(model.PUBLICATIONS, order["name"], order["public"], {}))
		try:
			rendered = rendering.render_all(publication, self._antenna(publication, sample=order["sample"]))
			results = self._results(publication, rendered)
		except (Unreachable, WrongSecretKey, rendering.RenderingError) as error:
			return {"error": str(error)}
		preview = {
			document.filename: rendering.shown(document, one.content)
			for document, one in zip(publication.documents, rendered, strict=True)
		}
		return {"preview": preview, "results": results}

	def _antenna(self, publication: Publication, *, sample: bool) -> Antenna:
		"""L'antenne à rendre, d'exemple ou du moment, telle que cette publication la publie."""
		if sample:
			return narrowed(publication, antenna.sample(self.pusher.clock.now()))
		with self.pusher.open_push() as repository:
			found = self.pusher.read(
				repository, publication.trigger, {publication.name: replace(publication, enabled=True)}
			)
		assert found is not None, "une publication active a toujours une antenne à rendre"
		return narrowed(publication, found)

	def _results(self, publication: Publication, rendered: list[Rendered]) -> list[dict[str, Any]]:
		"""Une tentative vers chaque destination enregistrée de la publication, l'une après l'autre."""
		found = []
		for name in publication.destinations:
			destination = self._stored(name)
			if destination is not None:
				outcome = self.transports.attempt(destination, rendered)
				found.append(
					{"destination": destination.display(), "success": outcome.success, "reason": outcome.reason}
				)
		return found
