"""Le port des modes d'envoi du plugin « push » (https://github.com/dascritch/machincast/issues/1138).

Un mode d'envoi (Transport) dit comment les documents partent vers une destination, et quels champs le règlent dans
l'onglet « Destinations ». « push » a les siens, HTTP (machincast_push.http_transport) et le test local
(machincast_push.local_transport) ; un autre plugin en ajoute un en répondant au point POINT, comme « php_implant ».

Les réglages propres à un mode sont dans Destination.settings, ses secrets dans Destination.secrets, chacun sous ses
propres clés : « push » les garde et les enregistre sans les connaître, même quand le plugin du mode n'est pas activé.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Protocol, runtime_checkable

from machincast_push.model import Destination
from machincast_push.rendering import Rendered

if TYPE_CHECKING:
	from machincast_push.panel import Editor, Panel

POINT = "push.transports"


@dataclass(frozen=True)
class Outcome:
	"""Le résultat d'un envoi : réussi ou non, le statut HTTP s'il y en a un, la raison de l'échec, les tentatives."""

	success: bool
	status: int | None = None
	reason: str = ""
	attempts: int = 1
	answer: Mapping[str, str] = field(default_factory=dict)
	"""Les en-têtes de la réponse, leurs noms en minuscules."""


@runtime_checkable
class Transport(Protocol):
	"""Un mode d'envoi. Une classe qui en hérite n'a que les trois premières méthodes à écrire."""

	name: str
	"""Sa valeur dans les réglages d'une destination, « http »."""

	def label(self) -> str:
		"""Son nom dans la fenêtre, traduit."""
		...

	def attempt(self, destination: Destination, documents: Sequence[Rendered]) -> Outcome:
		"""Une tentative d'envoi de tous les documents."""
		...

	def panel(self, editor: "Editor") -> "Panel":
		"""Ses champs, dans l'onglet « Destinations » ; seul endroit où il importe Qt."""
		...

	def refusal(self, destination: Destination, filename: str) -> str:
		"""Pourquoi il ne peut pas envoyer un fichier de ce nom ; vide s'il le peut."""
		return ""

	def advice(self, destination: Destination, outcome: Outcome) -> str:
		"""Ce que « Tester la destination » ajoute à ce résultat."""
		return ""

	def notice(self, destinations: Sequence[Destination]) -> str:
		"""Ce qu'il signale de ses destinations dans le menu « Plugins » ; vide si rien ne demande une action."""
		return ""
