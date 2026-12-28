"""L'adaptateur PostgreSQL des fenêtres du menu « Maintenance » (https://github.com/dascritch/machincast/issues/1159)."""

import psycopg
from psycopg.rows import TupleRow

from machincast.indexer.__main__ import EXECUTABLE
from machincast.interface.maintenance_repository import DeletedElement, IndexedDirectory, Status
from machincast.interface.queries import banks, deletion, indexing
from machincast.interface.transaction_postgres import transaction


class PostgresMaintenance:
	def __init__(self, connection: psycopg.Connection[TupleRow]) -> None:
		self.connection = connection

	def status(self) -> Status:
		with transaction(self.connection):
			return indexing.status(self.connection, EXECUTABLE)

	def directories(self) -> list[IndexedDirectory]:
		with transaction(self.connection):
			return banks.all_directories(self.connection)

	def deleted_elements(self) -> list[DeletedElement]:
		with transaction(self.connection):
			return deletion.deleted_elements(self.connection)
