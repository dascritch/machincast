"""L'adaptateur PostgreSQL du calendrier de la grille (https://github.com/dascritch/machincast/issues/1159)."""

from dataclasses import dataclass
from datetime import datetime

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.calendar_ports import CalendarPorts
from machincast.interface.calendar_repository import StoredPeriod, StoredWeek
from machincast.interface.event_sessions_postgres import PostgresEventSessions
from machincast.interface.plugin_questions_postgres import asking
from machincast.interface.queries import calendar as queries
from machincast.interface.transaction_postgres import transaction
from machincast.shared.grid_repository import GridRepository


@dataclass(frozen=True)
class PostgresCalendar:
	connection: psycopg.Connection[TupleRow]
	grid: GridRepository
	"""Sur la même connexion."""

	def period(self, since: datetime, until: datetime) -> StoredPeriod:
		with transaction(self.connection):
			return StoredPeriod(
				self.grid.grid_with_deleted(),
				queries.public_names(self.connection),
				queries.airplay(self.connection, since.astimezone(), until.astimezone()),
			)

	def typical_week(self) -> StoredWeek:
		with transaction(self.connection):
			return StoredWeek(self.grid.own_events(), self.grid.slots(), queries.public_names(self.connection))


def calendar_ports(connection: psycopg.Connection[TupleRow], grid: GridRepository) -> CalendarPorts:
	"""Tous les ports du calendrier, sur la connexion de l'interface."""
	return CalendarPorts(
		PostgresCalendar(connection, grid), grid, PostgresEventSessions(connection), asking(connection)
	)
