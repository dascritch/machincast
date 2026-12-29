"""Le port des actions sur plusieurs sonores ou plusieurs banques à la fois
(https://github.com/dascritch/machincast/issues/1159, machincast.interface.groups). L'adaptateur est
machincast.interface.groups_postgres, la doublure des tests tests.doubles.groups. L'état des sonores a le sien,
machincast.interface.sound_states_repository.

Chaque opération dit ce qui a réellement changé, que la barre d'état annonce."""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class Moved:
	"""Des sonores ajoutés à des banques, ou qui en sont retirés."""

	sounds: int
	"""Combien de sonores, un même sonore ne comptant qu'une fois."""
	banks: int
	"""Combien de banques ont changé."""


class GroupsRepository(Protocol):
	"""Chaque opération lève Unreachable (machincast.plugins.repository) quand la base ne répond pas ; ce qu'elle écrit
	l'est d'un bloc."""

	def banks_of(self, sounds: list[int]) -> list[int]:
		"""Les banques où figure l'un de ces sonores, par nom."""
		...

	def bank_names(self, banks: list[int]) -> list[str]:
		"""Leurs noms, dans l'ordre donné, sans celles qui ne sont plus en base."""
		...

	def add(self, sounds: list[int], banks: list[int]) -> Moved:
		"""Chaque sonore va à la fin de chaque banque, dans l'ordre donné, sauf s'il y est déjà."""
		...

	def remove(self, sounds: list[int], banks: list[int]) -> Moved:
		"""Les sonores quittent ces banques, où les positions restantes se resserrent."""
		...

	def ask_audit(self, sounds: list[int]) -> int:
		"""Demande l'audit complet des fichiers parmi ces sonores ; leur nombre."""
		...

	def ask_bank_audit(self, banks: list[int]) -> int:
		"""Demande l'audit complet des fichiers de ces banques ; leur nombre, un même fichier ne comptant qu'une fois."""
		...

	def hide(self, banks: list[int], *, value: bool | None) -> int:
		"""Le masquage de l'artiste et du titre de ces banques ; None, selon le sonore. Leur nombre."""
		...
