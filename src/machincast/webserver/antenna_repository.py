"""Le port de l'antenne passée : ses derniers passages et ses incidents
(https://github.com/dascritch/machincast/issues/1177).

Il complète le port de l'historique de Machin player, machincast.player.airplay_repository.AirplayRepository, sans le
dupliquer : les écritures de l'airplay et du log restent au player, l'intranet n'en fait que ces deux lectures.
L'adaptateur PostgreSQL est machincast.webserver.antenna_postgres, la doublure des tests tests.doubles.antenna.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Protocol

INCIDENTS = 100
"""Incidents lus au plus, les plus récents."""
PLAYS = 5
"""Passages lus au plus, les plus récents."""


@dataclass(frozen=True)
class Incident:
	"""Un incident du log, avec ce qu'il cite."""

	id: int
	logged_at: datetime
	kind: str
	message: str
	sound_id: int | None
	bank_id: int | None
	event_id: int | None
	sound: str | None
	bank: str | None
	event: str | None


@dataclass(frozen=True)
class PastPlay:
	"""Un passage terminé, avec ce qui l'a joué."""

	sound_id: int | None
	artist: str | None
	title: str | None
	location: str | None
	start: datetime
	end: datetime
	duration: timedelta
	event_id: int | None
	event: str | None
	sequence_id: int | None
	sequence: str | None
	bank_id: int | None
	bank: str | None


class AntennaRepository(Protocol):
	"""Les lectures de l'antenne passée, au rôle machincast_webserver."""

	def incidents(self, count: int = INCIDENTS) -> list[Incident]:
		"""Les incidents seulement, les plus récents en tête."""
		...

	def previous_plays(self, count: int = PLAYS) -> list[PastPlay]:
		"""Les derniers passages terminés, le plus récent en tête."""
		...
