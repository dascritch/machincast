"""L'adaptateur PostgreSQL de l'onglet Simulation (https://github.com/dascritch/machincast/issues/1159)."""

from machincast.interface.kinds_postgres import PostgresKinds
from machincast.interface.queries import events as queries
from machincast.interface.transaction_postgres import transaction


class PostgresSimulatedEvents(PostgresKinds):
	def events_by_name(self) -> dict[str, int]:
		with transaction(self.connection):
			return queries.identifiers_by_name(self.connection)
