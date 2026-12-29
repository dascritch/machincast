"""L'adaptateur PostgreSQL des activations qui s'annulent (https://github.com/dascritch/machincast/issues/1159)."""

from dataclasses import dataclass

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.enablings_repository import Enabling
from machincast.interface.queries import groups as queries
from machincast.interface.transaction_postgres import transaction


@dataclass(frozen=True)
class PostgresEnablings:
	connection: psycopg.Connection[TupleRow]

	def enabling(self, sound: int) -> Enabling | None:
		with transaction(self.connection):
			return queries.enabling(self.connection, sound)

	def undo(self, sounds: list[int]) -> int:
		with transaction(self.connection):
			return queries.undo_enabling(self.connection, sounds)
