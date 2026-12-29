"""Le port de ce que la base a déjà (https://github.com/dascritch/machincast/issues/1159) : la fenêtre
(machincast.interface.window) en déduit les onglets et les invitations à montrer. L'adaptateur est
machincast.interface.presence_postgres, la doublure des tests tests.doubles.presence."""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class EventPresence:
	"""Les événements qui ne sont pas supprimés (https://github.com/dascritch/machincast/issues/882)."""

	exist: bool
	bounded: bool
	"""L'un d'eux est borné dans le temps, par un début ou une fin."""


class PresenceRepository(Protocol):
	"""Chaque opération lève Unreachable (machincast.plugins.repository) quand la base ne répond pas."""

	def events(self) -> EventPresence: ...

	def feeds(self) -> bool:
		"""Un feed au moins est en base (https://github.com/dascritch/machincast/issues/374)."""
		...

	def accounts(self) -> bool:
		"""Un compte de l'intranet au moins est en base (https://github.com/dascritch/machincast/issues/374)."""
		...
