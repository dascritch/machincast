"""L'adaptateur PostgreSQL de la suppression d'un élément (https://github.com/dascritch/machincast/issues/1159)."""

from dataclasses import dataclass
from datetime import datetime

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.deletion_repository import StoredDeletion
from machincast.interface.queries import deletion as queries
from machincast.interface.transaction_postgres import transaction


@dataclass(frozen=True)
class PostgresDeletion:
	connection: psycopg.Connection[TupleRow]
	category: str

	def deleted_at(self, identifier: int) -> datetime | None:
		with transaction(self.connection):
			return queries.deleted_at(self.connection, self.category, identifier)

	def stored(self, identifier: int) -> StoredDeletion | None:
		with transaction(self.connection):
			return queries.stored(self.connection, self.category, identifier)

	def delete(self, identifier: int, instant: datetime) -> None:
		with transaction(self.connection):
			queries.delete(self.connection, self.category, identifier, instant)

	def taken_by(self, identifier: int) -> str | None:
		with transaction(self.connection):
			return queries.taken_by(self.connection, self.category, identifier)

	def restore(self, identifier: int) -> None:
		with transaction(self.connection):
			queries.restore(self.connection, self.category, identifier)
