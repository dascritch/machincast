"""L'adaptateur PostgreSQL des feeds des entrées audio (https://github.com/dascritch/machincast/issues/1159)."""

from contextlib import AbstractContextManager
from dataclasses import dataclass

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.queries import feeds as queries
from machincast.interface.transaction_postgres import transaction


@dataclass(frozen=True)
class PostgresInputFeeds:
	connection: psycopg.Connection[TupleRow]

	def feeds(self) -> dict[str, int]:
		with transaction(self.connection):
			return queries.input_feeds(self.connection)

	def name_taken(self, name: str, identifier: int | None) -> bool:
		with transaction(self.connection):
			return queries.name_taken(self.connection, name, identifier)

	def insert(self, name: str, device: str) -> None:
		with transaction(self.connection):
			queries.insert_input(self.connection, name, device)

	def change_name(self, identifier: int, name: str) -> None:
		with transaction(self.connection):
			queries.give_name(self.connection, identifier, name)

	def together(self) -> AbstractContextManager[None]:
		return transaction(self.connection)
