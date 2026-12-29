"""L'adaptateur PostgreSQL de la fenêtre « Vérifier la grille » (https://github.com/dascritch/machincast/issues/1159)."""

from contextlib import AbstractContextManager
from dataclasses import dataclass
from datetime import date

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.grid_check_repository import CancelledSession
from machincast.interface.queries import calendar as queries
from machincast.interface.transaction_postgres import transaction


@dataclass(frozen=True)
class PostgresGridCheck:
	connection: psycopg.Connection[TupleRow]

	def cancelled_sessions(self, since: date) -> list[CancelledSession]:
		with transaction(self.connection):
			return queries.cancelled_sessions(self.connection, since)

	def reinstate(self, session: CancelledSession) -> None:
		with transaction(self.connection):
			queries.reinstate_session(self.connection, session.event, session.day)

	def together(self) -> AbstractContextManager[None]:
		return transaction(self.connection)
