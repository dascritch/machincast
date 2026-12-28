"""Le port des modes d'envoi du plugin « push » (https://github.com/dascritch/machincast/issues/1138).

Un mode d'envoi (Transport) dit comment les documents partent vers une destination, et quels champs le règlent dans
l'onglet « Destinations ». « push » n'a que le sien, HTTP (machincast_push.http_transport) ; un autre plugin en ajoute un
en répondant au point POINT, comme « php_implant ».

Les réglages propres à un mode sont dans Destination.settings, ses secrets dans Destination.secrets, sous le nom du mode :
« push » les garde et les enregistre sans les connaître, même quand le plugin du mode n'est pas activé.

Un mode dépose des fichiers, ou envoie des messages (https://github.com/dascritch/machincast/issues/1152). Un fichier
renvoyé remplace le même : au moindre doute, « push » le renvoie. Un message renvoyé se lirait deux fois : il ne part que
quand son contenu change (machincast_push.pushing).
"""

from collections.abc import Callable, Mapping, Sequence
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
	body: bytes = field(default=b"", repr=False)
	"""Le corps de la réponse."""


class Refused(Exception):
	"""Un envoi qui n'a pas eu lieu, et pourquoi : ce que lève un mode bâti sur Deposit ou Messenger."""


@runtime_checkable
class Transport(Protocol):
	"""Un mode d'envoi. Une classe qui en hérite n'a que les trois premières méthodes à écrire."""

	name: str
	"""Sa valeur dans les réglages d'une destination, « http »."""
	message: bool = False
	"""Vrai si un envoi est un message, qu'on lit une fois ; faux si c'est un dépôt de fichiers."""

	def label(self) -> str:
		"""Son nom dans la fenêtre, traduit."""
		...

	def attempt(self, destination: Destination, documents: Sequence[Rendered]) -> Outcome:
		"""Une tentative d'envoi de tous les documents."""
		...

	def panel(self, editor: "Editor") -> "Panel":
		"""Ses champs, dans l'onglet « Destinations » ; seul endroit où il importe Qt."""
		...

	def trial(self, destination: Destination, documents: Sequence[Rendered]) -> Outcome:
		"""Un essai, commandé de la fenêtre : un envoi comme un autre, sauf pour un mode dont les messages sont publics."""
		return self.attempt(destination, documents)

	def refusal(self, destination: Destination, filename: str) -> str:
		"""Pourquoi il ne peut pas envoyer un fichier de ce nom ; vide s'il le peut."""
		return ""

	def advice(self, destination: Destination, outcome: Outcome) -> str:
		"""Ce que « Tester la destination » ajoute à ce résultat."""
		return ""

	def notice(self, destinations: Sequence[Destination]) -> str:
		"""Ce qu'il signale de ses destinations dans le menu « Plugins » ; vide si rien ne demande une action."""
		return ""


def outcome_of(done: Callable[[], str]) -> Outcome:
	"""Le résultat de cet envoi, qui dit ce qu'il en est, ou lève Refused, ou ValueError pour un réglage mal écrit."""
	try:
		return Outcome(success=True, reason=done())
	except (Refused, ValueError) as error:
		return Outcome(success=False, reason=str(error))
