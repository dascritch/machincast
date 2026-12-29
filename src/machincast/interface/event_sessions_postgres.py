"""L'adaptateur PostgreSQL des sessions d'un événement (https://github.com/dascritch/machincast/issues/1159), aussi pour le plugin des
émissions en alternance."""

from contextlib import AbstractContextManager
from dataclasses import dataclass

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.queries import calendar as queries
from machincast.interface.sessions import Session
from machincast.interface.transaction_postgres import transaction


@dataclass(frozen=True)
class PostgresEventSessions:
	connection: psycopg.Connection[TupleRow]

	def skip(self, session: Session) -> None:
		with transaction(self.connection):
			queries.skip_session(self.connection, session.event.id, session.start.date())

	def reinstate(self, session: Session) -> None:
		with transaction(self.connection):
			queries.reinstate_session(self.connection, session.event.id, session.start.date())

	def schedule(self, session: Session, name: str) -> int:
		end = None
		if session.end is not None:
			end = session.end.astimezone()
		with transaction(self.connection):
			return queries.copy_event(self.connection, session.event.id, name, session.start.astimezone(), end)

	def name_taken(self, name: str) -> bool:
		with transaction(self.connection):
			return queries.name_taken(self.connection, name)

	def together(self) -> AbstractContextManager[None]:
		return transaction(self.connection)
