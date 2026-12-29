"""L'adaptateur PostgreSQL de ce qui se sert d'un sonore (https://github.com/dascritch/machincast/issues/1159)."""

from dataclasses import dataclass

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.queries import sounds as queries
from machincast.interface.sound_uses_repository import Relation, SoundPlay
from machincast.interface.transaction_postgres import transaction


@dataclass(frozen=True)
class PostgresSoundUses:
	connection: psycopg.Connection[TupleRow]

	def relations(self, identifier: int) -> list[Relation]:
		with transaction(self.connection):
			return queries.relations(self.connection, identifier)

	def remove(self, identifier: int, category: str, item: int) -> None:
		with transaction(self.connection):
			queries.remove_relation(self.connection, category, item, identifier)

	def bank_directories(self, bank: int) -> list[str]:
		with transaction(self.connection):
			return queries.bank_directories(self.connection, bank)

	def plays(self, identifier: int, limit: int) -> list[SoundPlay]:
		with transaction(self.connection):
			return queries.plays(self.connection, identifier, limit)
