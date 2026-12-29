"""L'adaptateur PostgreSQL de ce que la base a déjà (https://github.com/dascritch/machincast/issues/1159)."""

from dataclasses import dataclass

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.presence_repository import EventPresence
from machincast.interface.queries import api_users, events, feeds
from machincast.interface.transaction_postgres import transaction


@dataclass(frozen=True)
class PostgresPresence:
	connection: psycopg.Connection[TupleRow]

	def events(self) -> EventPresence:
		with transaction(self.connection):
			return events.presence(self.connection)

	def feeds(self) -> bool:
		with transaction(self.connection):
			return feeds.exist(self.connection)

	def accounts(self) -> bool:
		with transaction(self.connection):
			return api_users.exist(self.connection)
