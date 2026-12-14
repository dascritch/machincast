"""Adaptateur PostgreSQL du port des sonores (https://github.com/dascritch/machincast/issues/772).

Façade : il délègue aux fonctions existantes (machincast.player.banks, queries),
sans changer le SQL.
"""

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

import psycopg
from psycopg.rows import TupleRow

from machincast.conversion import integer_or_none
from machincast.fingerprint import audited_since_modification
from machincast.player import banks, queries
from machincast.player.airplay_repository import AirplayRepository
from machincast.player.broadcast_types import read_parameters
from machincast.player.files import check_before_playback
from machincast.player.history import History
from machincast.player.sound_repository import PlayParameters, SoundFileRecord, SoundHealth
from machincast.randomness import Randomness

if TYPE_CHECKING:
	from machincast.configuration import Crossfades
	from machincast.player.broadcast_types import Parameters
	from machincast.player.rundown import Choice


class PostgresRepository:
	"""Adaptateur PostgreSQL pour SoundRepository."""

	def __init__(self, connection: psycopg.Connection[TupleRow]) -> None:
		self.connection = connection

	@contextmanager
	def transaction(self) -> Generator[None]:
		with self.connection.transaction():
			yield

	def choose_sound(
		self,
		bank: int,
		instant: datetime,
		randomness: Randomness,
		excluded_list: frozenset[int],
		airplay: AirplayRepository,
		history: History,
	) -> int | None:
		return banks.choose_sound(self.connection, bank, instant, randomness, excluded_list, history)

	def playable_sound(
		self,
		sound: int,
		instant: datetime,
		airplay: AirplayRepository,
		history: History,
	) -> bool:
		return banks.playable_sound(self.connection, sound, instant, history)

	def file_on_record(self, sound: int) -> SoundFileRecord | None:
		line = queries.file_on_record(self.connection, sound)
		if line is None:
			return None
		modified = line[1] if isinstance(line[1], datetime) else None
		return SoundFileRecord(
			location=str(line[0]) if line[0] is not None else None,
			modified_at=modified,
			size=integer_or_none(line[2]),
		)

	def needs_audit(self, sound: int) -> bool:
		line = queries.file_audit(self.connection, sound)
		# Seul un fichier a un emplacement : la base le garantit (contrainte sounds_file_or_stream).
		if (line is None) or (line[0] is None):
			return False
		location, audited_at, modified_at, size = line
		return not audited_since_modification(Path(str(location)), modified_at, size, audited_at)

	def health(self, sound: int) -> SoundHealth | None:
		line = queries.health(self.connection, sound)
		if line is None:
			return None
		sound_type, state, location, last = line
		return SoundHealth(
			sound_type=str(sound_type),
			state=str(state),
			location=str(location) if location is not None else None,
			last=bool(last) if last is not None else None,
		)

	def sound_properties(self, sound: int) -> dict[str, Any]:
		line = queries.sound_properties(self.connection, sound)
		if (line is not None) and (isinstance(line[0], dict)):
			return dict(line[0])
		return {}

	def listed_files(self, events: list[int]) -> dict[int, list[tuple[int, str | None]]]:
		found: dict[int, list[tuple[int, str | None]]] = {}
		for event in events:
			found[event] = []
		for event, sound, location in queries.listed_files(self.connection, events):
			found[int(str(event))].append((int(str(sound)), str(location)))
		return found

	def play_parameters(
		self,
		choice: Choice,
		defects: Crossfades,
		key: str | None,
		history: History,
	) -> PlayParameters:
		parameters = self.reading_parameters(choice, defects, key)
		path: Path | str | None = parameters.address
		if not parameters.stream:
			path = check_before_playback(self.connection, choice.sound, history)
		return PlayParameters(parameters=parameters, path=path)

	def reading_parameters(self, choice: Choice, defects: Crossfades, key: str | None) -> Parameters:
		return read_parameters(self.connection, choice, defects, key)
