"""L'adaptateur PostgreSQL des connexions à distance à valider (https://github.com/dascritch/machincast/issues/1159). Ses
requêtes sont celles des comptes de l'intranet, que l'onglet « API » partage."""

from dataclasses import dataclass

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.queries import api_users as queries
from machincast.interface.remote_connections_repository import Pending
from machincast.interface.transaction_postgres import transaction


@dataclass(frozen=True)
class PostgresRemoteConnections:
	connection: psycopg.Connection[TupleRow]

	def pending(self) -> list[Pending]:
		with transaction(self.connection):
			return queries.pending(self.connection)

	def accept(self, identifier: int) -> None:
		with transaction(self.connection):
			queries.accept(self.connection, identifier)

	def refuse(self, identifier: int) -> None:
		with transaction(self.connection):
			queries.invalidate(self.connection, identifier)
