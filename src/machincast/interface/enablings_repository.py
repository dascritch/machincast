"""Le port des activations qui s'annulent (https://github.com/dascritch/machincast/issues/1159,
https://github.com/dascritch/machincast/issues/962, machincast.interface.window). « Activer maintenant »
(machincast.interface.sound_states_repository) garde ce qu'était chaque sonore qu'il change. L'adaptateur est
machincast.interface.enablings_postgres, la doublure des tests tests.doubles.enablings."""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol


@dataclass(frozen=True)
class Enabling:
	"""Une activation, et les sonores qu'elle a changés."""

	instant: datetime
	sounds: list[int]
	"""Ceux qui sont toujours actifs ou programmés, par identifiant."""


class EnablingsRepository(Protocol):
	"""Chaque opération lève Unreachable (machincast.plugins.repository) quand la base ne répond pas."""

	def enabling(self, sound: int) -> Enabling | None:
		"""L'activation qui a changé ce sonore ; None s'il n'a pas été activé ainsi, ou n'est plus ni actif ni
		programmé."""
		...

	def undo(self, sounds: list[int]) -> int:
		"""Ces sonores retrouvent l'état et la date de début qu'ils avaient avant ; le nombre de ceux qui changent."""
		...
