"""L'adaptateur PostgreSQL de l'onglet Simulation (https://github.com/dascritch/machincast/issues/1159)."""

from collections.abc import Sequence

from machincast.interface.kinds_postgres import PostgresKinds
from machincast.interface.queries import events as queries
from machincast.interface.queries import sounds as sound_queries
from machincast.interface.transaction_postgres import transaction


class PostgresSimulatedEvents(PostgresKinds):
	def events_by_name(self) -> dict[str, int]:
		with transaction(self.connection):
			return queries.identifiers_by_name(self.connection)

	def sounds_by_location(self, locations: Sequence[str]) -> dict[str, int]:
		with transaction(self.connection):
			return sound_queries.identifiers_by_location(self.connection, locations)
