"""L'adaptateur PostgreSQL du fil musical garanti (https://github.com/dascritch/machincast/issues/1159)."""

from contextlib import AbstractContextManager
from dataclasses import dataclass

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.queries import events as queries
from machincast.interface.transaction_postgres import transaction


@dataclass(frozen=True)
class PostgresBackground:
	connection: psycopg.Connection[TupleRow]

	def exists(self) -> bool:
		with transaction(self.connection):
			return queries.background_programming_exists(self.connection)

	def names_like(self, name: str) -> set[str]:
		with transaction(self.connection):
			return queries.names_like(self.connection, name)

	def insert(self, name: str, created_for: str) -> None:
		with transaction(self.connection):
			queries.insert_background_programming(self.connection, name, created_for)

	def together(self) -> AbstractContextManager[None]:
		return transaction(self.connection)
