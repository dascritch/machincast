"""L'adaptateur PostgreSQL de la fiche d'une séquence (https://github.com/dascritch/machincast/issues/1159)."""

from dataclasses import dataclass

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.insertions_repository import Named
from machincast.interface.queries import sequences as queries
from machincast.interface.sequences_repository import StoredSequence
from machincast.interface.transaction_postgres import transaction
from machincast.shared.queries import sequence_name_taken


@dataclass(frozen=True)
class PostgresSequences:
	connection: psycopg.Connection[TupleRow]

	def sequence(self, identifier: int) -> StoredSequence | None:
		with transaction(self.connection):
			return queries.read_sequence(self.connection, identifier)

	def events_calling(self, identifier: int) -> list[Named]:
		with transaction(self.connection):
			return queries.events_calling(self.connection, identifier)

	def insert(self, sequence: StoredSequence) -> int:
		with transaction(self.connection):
			return queries.insert(self.connection, sequence)

	def update(self, identifier: int, sequence: StoredSequence) -> None:
		with transaction(self.connection):
			queries.update(self.connection, identifier, sequence)

	def name_taken(self, name: str, identifier: int | None) -> bool:
		with transaction(self.connection):
			return sequence_name_taken(self.connection, name, identifier)
