"""Port de la diffusion en stream (https://github.com/dascritch/machincast/issues/920).

La station de Machin player, la fenêtre du plugin, ses fiches et le bandeau de l'interface l'ouvrent le temps d'une
transaction (machincast.plugins.repository.Opener), sans connexion. PostgresStreams (machincast_streaming.streams_postgres) le
réalise ; la suite de contrat (tests/contrat) vérifie aussi la doublure en mémoire, InMemoryStreams.
"""

from datetime import datetime
from typing import Protocol

from machincast_streaming.destinations import Destination
from machincast_streaming.states import State


class PasswordLost(Exception):
	"""Une destination renommée, sans clé : son mot de passe en base ne se lit pas, il faut le retaper."""


class StreamsRepository(Protocol):
	"""Les destinations, l'état de leurs flux, et leurs incidents.

	key est la clé des secrets : sans elle, les destinations se lisent sans leurs mots de passe ; une autre que celle qui
	les a chiffrés lève machincast.shared.parameters.WrongSecretKey."""

	def destinations(self, key: str | None) -> list[Destination]:
		"""Les destinations, dans l'ordre de leurs noms."""
		...

	def password(self, name: str, key: str | None) -> str:
		"""Le mot de passe d'une destination ; vide sans clé ou sans mot de passe."""
		...

	def save(self, destination: Destination, key: str | None, former: str | None = None) -> None:
		"""Enregistre une destination ; former, son nom d'avant, si elle en change. Un mot de passe vide garde celui déjà
		enregistré, même quand elle est renommée. Lève machincast.shared.parameters.MissingSecretKey pour un mot de passe à
		écrire sans clé, et PasswordLost."""
		...

	def remove(self, name: str) -> None: ...

	def states(self) -> dict[str, State]:
		"""L'état de chaque flux, par nom de destination."""
		...

	def write_state(self, state: State) -> None: ...

	def note_incident(self, kind: str, message: str, instant: datetime) -> None:
		"""Un incident au log."""
		...
