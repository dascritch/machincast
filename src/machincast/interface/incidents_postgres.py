"""L'adaptateur PostgreSQL de l'écran des incidents (https://github.com/dascritch/machincast/issues/1159)."""

from collections.abc import Sequence

from machincast.interface.filters import Filter
from machincast.interface.incidents_repository import LogEntry
from machincast.interface.kinds_postgres import PostgresKinds
from machincast.interface.queries import incidents as queries
from machincast.interface.transaction_postgres import transaction


class PostgresIncidents(PostgresKinds):
	def latest_entries(self, limit: int, filters: Sequence[Filter] = ()) -> list[LogEntry]:
		with transaction(self.connection):
			return queries.entries(self.connection, limit, filters)

	def latest_incidents(self, limit: int, filters: Sequence[Filter] = ()) -> list[LogEntry]:
		with transaction(self.connection):
			return queries.entries(self.connection, limit, filters, queries.WITHOUT_INFORMATION)
