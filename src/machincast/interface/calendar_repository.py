"""Le port du calendrier de la grille (https://github.com/dascritch/machincast/issues/1159,
machincast.interface.calendar). L'adaptateur est machincast.interface.calendar_postgres, la doublure des tests
tests.doubles.calendar. Les sessions d'un événement se sautent et se décalent par un autre port,
machincast.interface.event_sessions_repository.

Les moments sont en heure murale du poste."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from machincast.shared.grid import Event, Priority


@dataclass(frozen=True)
class Play:
	start: datetime
	end: datetime | None
	id_event: int | None
	name: str | None
	priority: Priority | None


@dataclass(frozen=True)
class StoredPeriod:
	"""Ce que la base dit d'un jour ou d'une semaine datés."""

	events: list[Event]
	"""La grille, avec ses événements supprimés (https://github.com/dascritch/machincast/issues/269)."""
	public_names: Mapping[int, str | None]
	plays: list[Play]
	"""Par début."""


@dataclass(frozen=True)
class StoredWeek:
	"""Ce que la base dit de la semaine type (https://github.com/dascritch/machincast/issues/757)."""

	events: list[Event]
	"""Tels qu'enregistrés, sans substitution."""
	slots: Mapping[int, tuple[int, ...]]
	"""Les événements que chacun fait jouer dans son créneau (machincast.shared.grid_repository)."""
	public_names: Mapping[int, str | None]


class CalendarRepository(Protocol):
	"""Chaque opération lève Unreachable (machincast.plugins.repository) quand la base ne répond pas."""

	def period(self, since: datetime, until: datetime) -> StoredPeriod:
		"""La grille entière, et les passages commencés depuis since, avant until."""
		...

	def typical_week(self) -> StoredWeek: ...
