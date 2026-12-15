"""La règle du nom interne d'une séquence (https://github.com/dascritch/machincast/issues/775).

Le service rend Ok avec le nom conformé (machincast.conformation), ou Err avec la raison du refus et le champ de la
fiche en cause. Il ne connaît ni Qt, ni la base : il reçoit un SequenceNames, le besoin d'un seul port, que
ScheduleRepository (machincast.player.schedule_repository) étend. La fiche traduit le refus en Refusal.

Ce module n'importe ni Qt, ni psycopg, ni machincast.player, ni machincast.interface.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Protocol

from machincast.conformation import conform
from machincast.shared.result import Err, Ok, Result

FIELD = "internal_name"
"""Le champ de la fiche qui porte le nom interne."""


class SequenceNames(Protocol):
	"""Ce dont la règle du nom a besoin : savoir si un nom est déjà pris."""

	def name_taken(self, name: str, identifier: int | None) -> bool:
		"""Vrai si une autre séquence, non supprimée, porte ce nom ; identifier est celle qui s'enregistre, None pour une
		nouvelle."""
		...


class NameProblem(Enum):
	"""Pourquoi le nom est refusé."""

	REQUIRED = "required"
	"""Le nom est vide, une fois conformé."""
	TAKEN = "taken"
	"""Une autre séquence porte déjà ce nom."""


@dataclass(frozen=True)
class NameRefusal:
	"""Le refus du nom : sa raison, le champ en cause, et le nom conformé."""

	reason: NameProblem
	field: str
	name: str


def check_name(names: SequenceNames, text: str, identifier: int | None) -> Result[str, NameRefusal]:
	"""Le nom conformé de la séquence, s'il est acceptable ; sinon la raison du refus."""
	name = conform(text)
	if name == "":
		return Err(NameRefusal(NameProblem.REQUIRED, FIELD, name))
	if names.name_taken(name, identifier):
		return Err(NameRefusal(NameProblem.TAKEN, FIELD, name))
	return Ok(name)
