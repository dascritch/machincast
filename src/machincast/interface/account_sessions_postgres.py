"""L'adaptateur PostgreSQL des sessions d'un compte de l'intranet
(https://github.com/dascritch/machincast/issues/1159)."""

from dataclasses import dataclass

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.account_sessions_repository import Opened
from machincast.interface.queries import api_users as queries
from machincast.interface.transaction_postgres import transaction


@dataclass(frozen=True)
class PostgresAccountSessions:
	connection: psycopg.Connection[TupleRow]

	def sessions(self, account: int) -> list[Opened]:
		with transaction(self.connection):
			return queries.sessions_of(self.connection, account)

	def create(self, account: int, token_hash: str, hours: int) -> None:
		with transaction(self.connection):
			queries.create_session(self.connection, account, token_hash, hours)

	def invalidate(self, session: int) -> None:
		with transaction(self.connection):
			queries.invalidate(self.connection, session)
