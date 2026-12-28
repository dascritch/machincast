"""L'adaptateur PostgreSQL de l'écran des incidents (https://github.com/dascritch/machincast/issues/1159)."""

from machincast.interface.incidents_repository import LogEntry
from machincast.interface.kinds_postgres import PostgresKinds
from machincast.interface.queries import incidents as queries
from machincast.interface.transaction_postgres import transaction


class PostgresIncidents(PostgresKinds):
	def latest_entries(self, limit: int) -> list[LogEntry]:
		with transaction(self.connection):
			return queries.entries(self.connection, limit)

	def latest_incidents(self, limit: int) -> list[LogEntry]:
		with transaction(self.connection):
			return queries.entries(self.connection, limit, queries.WITHOUT_INFORMATION)
