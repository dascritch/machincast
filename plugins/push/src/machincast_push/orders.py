"""Ce que la fenêtre de « push » ordonne à Machin cast, et ce qu'il en fait (https://github.com/dascritch/machincast/issues/1153).

La fenêtre n'envoie rien : elle commande un essai ou un renvoi, tels qu'elle montre la destination ou la publication, même
pas encore enregistrées ; Machin cast rend les documents, les envoie, une seule tentative par destination, et répond. Ce
que dit un essai vaut donc pour les envois : même programme, même compte, mêmes droits.

- TRIAL : le document d'essai, à une destination (trial).
- SEND : les documents d'une publication, à chacune de ses destinations enregistrées (sending_order), rendus sur l'antenne
  d'exemple ou sur celle du moment.

Un ordre et sa réponse sont des objets JSON.
"""

import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from typing import Any

from machincast.plugins.repository import Unreachable
from machincast.shared.parameters import Parameter, WrongSecretKey
from machincast_push import antenna, model, rendering, sending
from machincast_push.antenna import Antenna
from machincast_push.model import Destination, Publication
from machincast_push.pushing import Pusher, narrowed
from machincast_push.rendering import Rendered
from machincast_push.transports import Transports

type Ask = Callable[[Mapping[str, Any]], dict[str, Any]]
"""Donne un ordre à Machin cast, et rend sa réponse ; lève machincast.shared.cast_orders.NotDone."""

TRIAL, SEND = "trial", "send"


def trial(destination: Destination) -> dict[str, Any]:
	"""Essayer cette destination, avec ses secrets, enregistrés ou tout juste tapés."""
	return {
		"order": TRIAL,
		"name": destination.name,
		"public": model.destination_public(destination),
		"secret": dict(destination.secrets),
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

	def _try(self, order: Mapping[str, Any]) -> dict[str, Any]:
		destination = model.destination_from(
			Parameter(model.DESTINATIONS, order["name"], order["public"], order["secret"])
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
			with self.pusher.open_push() as repository:
				destinations = repository.destinations(self.pusher.key)
				found: Antenna | None = antenna.sample(self.pusher.clock.now())
				if not order["sample"]:
					found = self.pusher.read(
						repository, publication.trigger, {publication.name: replace(publication, enabled=True)}
					)
		except (Unreachable, WrongSecretKey) as error:
			return {"error": str(error)}
		assert found is not None, "une publication active a toujours une antenne à rendre"
		try:
			rendered = rendering.render_all(publication, narrowed(publication, found))
		except rendering.RenderingError as error:
			return {"error": str(error)}
		preview = {
			document.filename: rendering.shown(document, one.content)
			for document, one in zip(publication.documents, rendered, strict=True)
		}
		return {"preview": preview, "results": self._results(publication, destinations, rendered)}

	def _results(
		self, publication: Publication, destinations: Mapping[str, Destination], rendered: list[Rendered]
	) -> list[dict[str, Any]]:
		"""Une tentative vers chaque destination enregistrée de la publication, l'une après l'autre."""
		found = []
		for name in publication.destinations:
			destination = destinations.get(name)
			if destination is not None:
				outcome = self.transports.attempt(destination, rendered)
				found.append(
					{"destination": destination.display(), "success": outcome.success, "reason": outcome.reason}
				)
		return found
