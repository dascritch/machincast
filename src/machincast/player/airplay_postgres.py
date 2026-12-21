"""Adaptateur PostgreSQL du port de l'historique et du log (https://github.com/dascritch/machincast/issues/772).

Façade : il délègue aux fonctions existantes (machincast.player.history, saving, expiry, queries),
sans changer le SQL. Le défaut de la diffusion, qui reçoit la connexion de la lecture.
"""

from collections.abc import Collection, Generator
from contextlib import contextmanager
from datetime import datetime

import psycopg
from psycopg.rows import TupleRow

from machincast.player.airplay_repository import Expiry, LastPlay, Play, PlayStart
from machincast.player.history import IN_DATABASE, History


class PostgresRepository:
	"""Adaptateur PostgreSQL pour AirplayRepository."""

	def __init__(self, connection: psycopg.Connection[TupleRow], history: History = IN_DATABASE) -> None:
		self.connection = connection
		self._history = history

	@contextmanager
	def transaction(self) -> Generator[None]:
		with self.connection.transaction():
			yield

	def record(
		self,
		level: str,
		kind: str,
		message: str,
		instant: datetime | None = None,
		sound: int | None = None,
		bank: int | None = None,
		event: int | None = None,
		origin: str | None = None,
		api_user: str | None = None,
	) -> None:
		"""Ajoute une ligne au log, par l'historique de la diffusion ; sans instant, l'heure du serveur PostgreSQL."""
		self._history.record(
			self.connection,
			level,
			kind,
			message,
			instant,
			sound,
			bank,
			event,
			origin=origin,
			api_user=api_user,
		)

	def begin_play(self, start: PlayStart) -> Play:
		return self._history.begin_play(self.connection, start)

	def finish_play(
		self,
		play: Play,
		instant: datetime,
		*,
		cut: bool = False,
		error: str | None = None,
		kind: str = "interrupted playback",
	) -> None:
		self._history.finish_play(self.connection, play, instant, cut=cut, error=error, kind=kind)

	def close_unfinished(self, instant: datetime) -> None:
		self._history.close_unfinished(self.connection, instant)

	def expire(self, instant: datetime, sound: int | None = None) -> list[Expiry]:
		return self._history.expire(self.connection, instant, sound)

	# Chaque lecture ferme sa transaction : sans elle, la connexion de la diffusion reste « idle in transaction », et
	# les passages et le log écrits ensuite ne sont jamais validés.

	def last_play(self) -> LastPlay | None:
		with self.connection.transaction():
			return self._history.last_play(self.connection)

	def last_item(self, event: int, since: datetime | None) -> int | None:
		with self.connection.transaction():
			return self._history.last_item(self.connection, event, since)

	def last_play_of_banks(self, banks: Collection[int]) -> datetime | None:
		with self.connection.transaction():
			return self._history.last_play_of_banks(self.connection, banks)

	def plays(self, sounds: Collection[int]) -> dict[int, int]:
		with self.connection.transaction():
			return self._history.plays(self.connection, sounds)

	def played_via_bank(self, bank: int) -> list[int]:
		with self.connection.transaction():
			return self._history.played_via_bank(self.connection, bank)

	def played_files(self, event: int, since: datetime, until: datetime | None) -> list[int]:
		with self.connection.transaction():
			return self._history.played_files(self.connection, event, since, until)
