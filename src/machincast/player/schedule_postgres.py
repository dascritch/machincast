"""Adaptateur PostgreSQL du port de l'ordonnanceur (https://github.com/dascritch/machincast/issues/773).

Façade : il délègue aux fonctions existantes (machincast.player.banks, shared.grid, queries, rundown),
sans changer le SQL. Le défaut de l'ordonnanceur, qui reçoit la connexion de la lecture.
"""

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from typing import TYPE_CHECKING

import psycopg
from psycopg.rows import TupleRow

from machincast.player import banks, queries
from machincast.shared.grid import Event, read_event, read_grid

if TYPE_CHECKING:
	from machincast.player.rundown import Item


class PostgresRepository:
	"""Adaptateur PostgreSQL pour ScheduleRepository."""

	def __init__(self, connection: psycopg.Connection[TupleRow]) -> None:
		self.connection = connection

	@contextmanager
	def transaction(self) -> Generator[None]:
		with self.connection.transaction():
			yield

	def has_no_repeat(self, bank: int) -> str | None:
		return banks.has_no_repeat(self.connection, bank)

	def grid(self) -> list[Event]:
		return read_grid(self.connection)

	def event(self, event_id: int) -> Event | None:
		return read_event(self.connection, event_id)

	def items(self, event_id: int) -> list[Item]:
		from machincast.player.rundown import read_items

		return read_items(self.connection, event_id)

	def item(self, item_id: int) -> Item | None:
		from machincast.player.rundown import read_item

		return read_item(self.connection, item_id)

	def grid_fingerprint(self) -> str:
		# Une lecture seule doit fermer sa transaction : sans elle, la connexion reste « idle in transaction ».
		with self.connection.transaction():
			line = queries.grid_fingerprint(self.connection)
		if (line is None) or (line[0] is None):
			return ""
		return str(line[0])

	def sequence_name(self, sequence_id: int) -> str | None:
		line = queries.sequence_name(self.connection, sequence_id)
		if (line is None) or (line[0] is None):
			return None
		return str(line[0])

	def sequence_and_bank_names(self, sequence_id: int, bank_id: int | None) -> tuple[str, str | None] | None:
		return queries.sequence_and_bank_names(self.connection, sequence_id, bank_id)

	def event_public_name(self, event_id: int) -> str | None:
		line = queries.event_public_name(self.connection, event_id)
		if (line is None) or (line[0] is None):
			return None
		return str(line[0])
