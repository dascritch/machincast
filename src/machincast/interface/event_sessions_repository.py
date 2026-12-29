"""Le port des sessions d'un événement : les sauter, les rétablir, les faire jouer à un autre moment
(https://github.com/dascritch/machincast/issues/1159, machincast.interface.sessions). L'adaptateur est
machincast.interface.event_sessions_postgres, la doublure des tests tests.doubles.event_sessions."""

from contextlib import AbstractContextManager
from typing import Protocol

from machincast.interface.sessions import Session


class EventSessionsRepository(Protocol):
	"""Chaque opération lève Unreachable (machincast.plugins.repository) quand la base ne répond pas."""

	def skip(self, session: Session) -> None:
		"""La session ne joue pas ; déjà sautée, elle le reste."""
		...

	def reinstate(self, session: Session) -> None:
		"""La session joue de nouveau."""
		...

	def schedule(self, session: Session, name: str) -> int:
		"""Fait jouer la session, à un moment où son événement ne joue pas
		(https://github.com/dascritch/machincast/issues/631, https://github.com/dascritch/machincast/issues/661) : une copie
		ponctuelle de son événement, de ce nom interne, de ce début et de cette fin, aux mêmes nom public, réglages et
		éléments. L'identifiant de la copie."""
		...

	def name_taken(self, name: str) -> bool:
		"""Un événement, non supprimé, porte ce nom interne."""
		...

	def together(self) -> AbstractContextManager[None]:
		"""Ce qui se lit et s'écrit dedans l'est tout ensemble : une erreur annule tout. Une lecture de la grille
		(machincast.shared.grid_repository) sur la même connexion en fait partie."""
		...
