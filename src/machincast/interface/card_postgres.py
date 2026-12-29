"""L'adaptateur PostgreSQL commun aux fiches (https://github.com/dascritch/machincast/issues/1159)."""

from contextlib import AbstractContextManager
from dataclasses import dataclass

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.queries import cards as queries
from machincast.interface.queries.deletion import ELEMENTS
from machincast.interface.transaction_postgres import transaction


@dataclass(frozen=True)
class PostgresCard:
	connection: psycopg.Connection[TupleRow]
	category: str

	def exists(self, identifier: int) -> bool:
		with transaction(self.connection):
			return queries.exists(self.connection, self._table(), identifier)

	def name_taken(self, name: str) -> bool:
		with transaction(self.connection):
			return queries.name_in_use(self.connection, self._table(), name)

	def row(self, identifier: int) -> dict[str, object]:
		with transaction(self.connection):
			return queries.row(self.connection, self._table(), identifier)

	def sounds_of_files(self, files: list[str]) -> dict[str, int]:
		with transaction(self.connection):
			return queries.sounds_of_files(self.connection, files)

	def add_sounds(self, files: list[str]) -> dict[str, int]:
		with transaction(self.connection):
			return queries.create_preview_sounds(self.connection, files)

	def together(self) -> AbstractContextManager[None]:
		return transaction(self.connection)

	def _table(self) -> str:
		return ELEMENTS[self.category].table
