"""Adaptateur PostgreSQL du port de l'ordonnanceur (https://github.com/dascritch/machincast/issues/773).

Façade : il délègue aux fonctions existantes (machincast.player.banks, shared.grid_postgres, queries, rundown),
sans changer le SQL. Le défaut de l'ordonnanceur, qui reçoit la connexion de la lecture.
"""

from __future__ import annotations

from collections.abc import Collection, Generator
from contextlib import contextmanager
from datetime import timedelta
from typing import TYPE_CHECKING, Any

import psycopg
from psycopg.rows import TupleRow

from machincast.player import banks, queries
from machincast.plugins.points import Points
from machincast.shared.grid import Event
from machincast.shared.grid_postgres import PostgresGrid
from machincast.shared.queries import sequence_name_taken

if TYPE_CHECKING:
	from machincast.player.rundown import Item


class PostgresRepository(PostgresGrid):
	"""Adaptateur PostgreSQL pour ScheduleRepository ; PostgresGrid lit la grille et les événements."""

	def __init__(self, connection: psycopg.Connection[TupleRow], points: Points | None) -> None:
		super().__init__(connection, points)
		self._known_grid: list[Event] = []
		self._known_version: str | None = None

	@contextmanager
	def transaction(self) -> Generator[None]:
		with self.connection.transaction():
			yield

	# Chaque lecture ferme sa transaction : sans elle, la connexion de la diffusion reste « idle in transaction », et
	# les passages et le log écrits ensuite ne sont jamais validés.

	def has_no_repeat(self, bank: int) -> str | None:
		with self.connection.transaction():
			return banks.has_no_repeat(self.connection, bank)

	def grid(self) -> list[Event]:
		"""La grille, relue seulement si elle a changé (https://github.com/dascritch/machincast/issues/1014) : un pas de la
		diffusion la demande plusieurs fois, vingt fois par seconde. Sa version se lit avant elle : un changement survenu
		entre les deux la fait relire à l'appel suivant."""
		with self.connection.transaction():
			version = queries.grid_version(self.connection)
			if version != self._known_version:
				self._known_grid = super().grid()
				self._known_version = version
		return list(self._known_grid)

	def items(self, event_id: int) -> list[Item]:
		from machincast.player.rundown import read_items

		with self.connection.transaction():
			return read_items(self.connection, event_id)

	def item(self, item_id: int) -> Item | None:
		from machincast.player.rundown import read_item

		with self.connection.transaction():
			return read_item(self.connection, item_id)

	def grid_fingerprint(self) -> str:
		with self.connection.transaction():
			line = queries.grid_fingerprint(self.connection)
		if (line is None) or (line[0] is None):
			return ""
		return str(line[0])

	def name_taken(self, name: str, identifier: int | None) -> bool:
		with self.connection.transaction():
			return sequence_name_taken(self.connection, name, identifier)

	def sequence_name(self, sequence_id: int) -> str | None:
		with self.connection.transaction():
			line = queries.sequence_name(self.connection, sequence_id)
		if (line is None) or (line[0] is None):
			return None
		return str(line[0])

	def sequence_and_bank_names(self, sequence_id: int, bank_id: int | None) -> tuple[str, str | None] | None:
		with self.connection.transaction():
			return queries.sequence_and_bank_names(self.connection, sequence_id, bank_id)

	def event_properties(self, event_id: int) -> dict[str, Any]:
		with self.connection.transaction():
			return queries.event_properties(self.connection, event_id)

	def bank_properties(self, bank_id: int) -> dict[str, Any]:
		with self.connection.transaction():
			return queries.bank_properties(self.connection, bank_id)

	def banks_named(self, names: Collection[str]) -> dict[str, int]:
		with self.connection.transaction():
			return queries.banks_named(self.connection, list(names))

	def sound_duration(self, sound: int) -> timedelta | None:
		with self.connection.transaction():
			return queries.sound_duration(self.connection, sound)

	def event_public_name(self, event_id: int) -> str | None:
		with self.connection.transaction():
			line = queries.event_public_name(self.connection, event_id)
		if (line is None) or (line[0] is None):
			return None
		return str(line[0])
