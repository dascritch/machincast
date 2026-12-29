"""L'adaptateur PostgreSQL de l'état des sonores (https://github.com/dascritch/machincast/issues/1159)."""

from dataclasses import dataclass

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.queries import groups as queries
from machincast.interface.transaction_postgres import transaction


@dataclass(frozen=True)
class PostgresSoundStates:
	connection: psycopg.Connection[TupleRow]

	def ask_recheck(self, sounds: list[int]) -> list[int]:
		with transaction(self.connection):
			return queries.ask_recheck(self.connection, sounds)
