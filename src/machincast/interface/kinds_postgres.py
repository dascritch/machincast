"""L'adaptateur PostgreSQL des genres d'éléments (https://github.com/dascritch/machincast/issues/1159)."""

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.kinds_repository import Counts
from machincast.interface.queries import kinds as queries
from machincast.interface.transaction_postgres import transaction


class PostgresKinds:
	def __init__(self, connection: psycopg.Connection[TupleRow]) -> None:
		self.connection = connection

	def counts(self) -> Counts:
		with transaction(self.connection):
			return queries.counts(self.connection)
