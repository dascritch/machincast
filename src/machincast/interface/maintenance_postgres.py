"""L'adaptateur PostgreSQL des fenêtres du menu « Maintenance » (https://github.com/dascritch/machincast/issues/1159)."""

from dataclasses import dataclass

import psycopg
from psycopg.rows import TupleRow

from machincast.indexer import EXECUTABLE
from machincast.interface.maintenance_repository import DeletedElement, IndexedDirectory, Status
from machincast.interface.queries import banks, deletion, indexing, storage
from machincast.interface.transaction_postgres import transaction


@dataclass(frozen=True)
class PostgresMaintenance:
	connection: psycopg.Connection[TupleRow]

	def status(self) -> Status:
		with transaction(self.connection):
			return indexing.status(self.connection, EXECUTABLE)

	def directories(self) -> list[IndexedDirectory]:
		with transaction(self.connection):
			return banks.all_directories(self.connection)

	def database_size(self) -> int:
		with transaction(self.connection):
			return storage.database_size(self.connection)

	def deleted_elements(self) -> list[DeletedElement]:
		with transaction(self.connection):
			return deletion.deleted_elements(self.connection)
