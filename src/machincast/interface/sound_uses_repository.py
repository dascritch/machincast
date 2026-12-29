"""Le port de ce qui se sert d'un sonore : les listes qui le citent, et ses passages à l'antenne
(https://github.com/dascritch/machincast/issues/1159, machincast.interface.sound_card). L'adaptateur est
machincast.interface.sound_uses_postgres, la doublure des tests tests.doubles.sound_uses."""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Protocol


@dataclass(frozen=True)
class Relation:
	"""Une séquence, une banque ou un événement qui cite le sonore."""

	category: str
	"""« sequence », « bank » ou « event »."""
	identifier: int
	name: str
	minimum: timedelta | None = None
	maximum: timedelta | None = None
	"""Les durées qu'une banque demande à ses sonores."""
	silence_detection: bool = False
	"""Une banque qui le joue sans ses silences détectés (https://github.com/dascritch/machincast/issues/672)."""


@dataclass(frozen=True)
class PlayIncident:
	"""Une alerte ou un incident du log, pendant un passage."""

	at: datetime
	kind: str
	message: str


@dataclass(frozen=True)
class SoundPlay:
	start: datetime
	end: datetime | None
	"""None pour le passage en cours."""
	duration: timedelta | None
	event: str | None
	sequence: str | None
	bank: str | None
	incidents: list[PlayIncident] = field(default_factory=list)


class SoundUsesRepository(Protocol):
	"""Chaque opération lève Unreachable (machincast.plugins.repository) quand la base ne répond pas."""

	def relations(self, identifier: int) -> list[Relation]:
		"""Les séquences, puis les banques, puis les événements, non supprimés, qui citent le sonore, par nom."""
		...

	def remove(self, identifier: int, category: str, item: int) -> None:
		"""Retire le sonore de cette séquence, de cette banque ou de cet événement, à toutes ses places."""
		...

	def bank_directories(self, bank: int) -> list[str]:
		"""Les répertoires que la banque indexe, par nom."""
		...

	def plays(self, identifier: int, limit: int) -> list[SoundPlay]:
		"""Ses derniers passages, du plus récent au plus ancien, au plus limit."""
		...
