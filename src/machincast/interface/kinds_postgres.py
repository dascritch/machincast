"""L'adaptateur PostgreSQL des genres d'éléments (https://github.com/dascritch/machincast/issues/1159)."""

from dataclasses import dataclass

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.kinds_repository import Counts
from machincast.interface.queries import kinds as queries
from machincast.interface.transaction_postgres import transaction


@dataclass(frozen=True)
class PostgresKinds:
	connection: psycopg.Connection[TupleRow]

	def counts(self) -> Counts:
		with transaction(self.connection):
			return queries.counts(self.connection)
