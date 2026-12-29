"""L'adaptateur PostgreSQL de la fiche d'une banque (https://github.com/dascritch/machincast/issues/1159)."""

from dataclasses import dataclass

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.banks_repository import StoredBank
from machincast.interface.queries import banks as queries
from machincast.interface.transaction_postgres import transaction


@dataclass(frozen=True)
class PostgresBanks:
	connection: psycopg.Connection[TupleRow]

	def bank(self, identifier: int) -> StoredBank | None:
		with transaction(self.connection):
			return queries.read_bank(self.connection, identifier)

	def name_taken(self, name: str, identifier: int | None) -> bool:
		with transaction(self.connection):
			return queries.name_taken(self.connection, name, identifier)

	def insert(self, bank: StoredBank) -> int:
		with transaction(self.connection):
			identifier = queries.insert(self.connection, bank)
			queries.replace_directories(self.connection, identifier, bank.directories)
			return identifier

	def update(self, identifier: int, bank: StoredBank) -> None:
		with transaction(self.connection):
			queries.update(self.connection, identifier, bank)
			queries.replace_directories(self.connection, identifier, bank.directories)
