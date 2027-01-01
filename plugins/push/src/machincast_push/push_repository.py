"""Ports du plugin « push » (https://github.com/dascritch/machincast/issues/916).

Machin cast et la fenêtre du plugin ouvrent un PushRepository le temps d'une transaction
(machincast.plugins.repository.Opener), sans connexion. L'antenne et la grille (machincast_push.antenna) n'en voient que
l'AirRepository. PostgresPush (machincast_push.push_postgres) réalise les deux ; la suite de contrat (tests/contrat) vérifie
aussi la doublure en mémoire, InMemoryPush.
"""

from collections.abc import Collection, Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Protocol

from machincast.player.outputs import Line
from machincast.shared.grid import Event
from machincast_push.model import Destination, Lines, Publication

MOST_INCIDENTS = 200
"""Les incidents d'un seul envoi ; les suivants partent avec le prochain."""


@dataclass(frozen=True)
class References:
	"""Ce qui fait jouer un sonore annoncé, par identifiant ; None sans l'un d'eux."""

	event: int | None = None
	sequence: int | None = None
	bank: int | None = None
	sound: int | None = None


@dataclass(frozen=True)
class Masks:
	"""Ce qu'il faut pour masquer un sonore annoncé, comme la page publique masque un passage."""

	hidings: tuple[bool | None, bool | None, bool | None, bool | None] = (None, None, None, None)
	"""Le masquage de l'événement, de la séquence, de la banque et du sonore ; None, non renseigné."""
	names: tuple[str | None, str | None, str | None, str | None] = (None, None, None, None)
	"""Les noms publics de l'événement, de la séquence et de la banque, puis le format général
	(https://github.com/dascritch/machincast/issues/170)."""


@dataclass(frozen=True)
class LogEntry:
	"""Une ligne du log (https://github.com/dascritch/machincast/issues/687) ; level, kind et message sont en anglais."""

	identifier: int
	at: datetime
	level: str
	kind: str
	message: str


class AirRepository(Protocol):
	"""Ce que les documents disent de l'antenne, de la grille et des incidents, qu'il ne fait que lire."""

	def grid(self) -> list[Event]:
		"""La grille en vigueur, telle que Machin player la lit."""
		...

	def event_names(self, identifiers: Collection[int]) -> Mapping[int, tuple[str, str | None]]:
		"""Le nom interne et le nom public de ces événements ; rien pour un inconnu."""
		...

	def masks(self, references: References) -> Masks: ...

	def plays(self, count: int) -> list[Line]:
		"""Les derniers passages de l'airplay, du plus récent au plus ancien."""
		...

	def recent_events(self) -> list[tuple[int | None, datetime]]:
		"""L'événement de chacun des derniers passages, celui qui prête son nom sinon le sien, et son début, du plus
		récent au plus ancien."""
		...

	def ongoing_event(self) -> int | None:
		"""L'événement du passage en cours, sans fin ; None sans passage en cours."""
		...

	def incidents(self, lines: Lines, after: int, since: datetime, until: datetime) -> list[LogEntry]:
		"""Ces lignes du log, après celle-ci, notées entre ces deux instants, dans leur ordre ;
		MOST_INCIDENTS au plus, les plus anciennes d'abord."""
		...


class PushRepository(AirRepository, Protocol):
	"""Les destinations et les publications, et les incidents de leurs envois.

	key est la clé des secrets : sans elle, une destination se lit sans ses secrets ; une autre que celle qui les a
	chiffrés lève machincast.shared.parameters.WrongSecretKey."""

	def destinations(self) -> dict[str, Destination]:
		"""Les destinations, par leur clé, sans leurs secrets."""
		...

	def destination(self, name: str, key: str | None) -> Destination | None:
		"""La destination de cette clé, avec ses secrets, pour lui envoyer ; None si elle n'existe pas."""
		...

	def kept_secrets(self, key: str | None) -> Mapping[str, Mapping[str, Any]]:
		"""Les secrets enregistrés de chaque destination, sans leurs valeurs : vrai à la place de chacun."""
		...

	def publications(self) -> dict[str, Publication]:
		"""Les publications, par nom."""
		...

	def save_destination(self, destination: Destination, secret_changes: Mapping[str, Any], key: str | None) -> None:
		"""Enregistre la destination, ses secrets chiffrés : un secret à None est retiré, les autres gardés. Sans clé, un
		secret à écrire lève machincast.shared.parameters.MissingSecretKey."""
		...

	def delete_destination(self, name: str) -> None: ...

	def save_publication(self, publication: Publication) -> None:
		"""Un autre déclencheur oublie ce que ses destinations ont reçu : told ne retient pas la même chose pour tous."""
		...

	def delete_publication(self, name: str) -> None: ...

	def note_incident(self, kind: str, message: str, instant: datetime) -> None:
		"""Un incident au log."""
		...

	def last_logged(self) -> int:
		"""La dernière ligne du log ; 0 pour un log vide."""
		...

	def told(self, publication: str, destination: str) -> int | None:
		"""Le dernier incident que cette destination a reçu de cette publication, ou l'heure de son dernier bilan ; None si
		elle n'en suit pas encore."""
		...

	def tell(self, publication: str, destination: str, last: int) -> None:
		"""Retient le dernier incident que cette destination a reçu, ou l'heure de son bilan ; il s'oublie avec la
		publication."""
		...
