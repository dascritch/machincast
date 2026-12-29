"""L'adaptateur PostgreSQL du sous-menu « Insérer après ce sonore »
(https://github.com/dascritch/machincast/issues/1159)."""

from dataclasses import dataclass

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.insertions_repository import Named
from machincast.interface.queries import targets as queries
from machincast.interface.transaction_postgres import transaction


@dataclass(frozen=True)
class PostgresInsertions:
	connection: psycopg.Connection[TupleRow]

	def sequences(self) -> list[Named]:
		return self._named("sequence")

	def banks(self) -> list[Named]:
		return self._named("bank")

	def _named(self, kind: str) -> list[Named]:
		with transaction(self.connection):
			return queries.named(self.connection, kind)
