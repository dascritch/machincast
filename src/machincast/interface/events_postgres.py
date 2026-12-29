"""L'adaptateur PostgreSQL de la fiche d'un événement (https://github.com/dascritch/machincast/issues/1159)."""

from dataclasses import dataclass

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.events_repository import DesignatedBy, StoredEvent
from machincast.interface.insertions_repository import Named
from machincast.interface.queries import events as queries
from machincast.interface.queries import lists as list_queries
from machincast.interface.transaction_postgres import transaction


@dataclass(frozen=True)
class PostgresEvents:
	connection: psycopg.Connection[TupleRow]

	def event(self, identifier: int) -> StoredEvent | None:
		with transaction(self.connection):
			return queries.read_event(self.connection, identifier)

	def fallbacks(self, except_event: int | None) -> list[Named]:
		with transaction(self.connection):
			return queries.fallbacks(self.connection, except_event)

	def name_taken(self, name: str, identifier: int | None) -> bool:
		with transaction(self.connection):
			return queries.name_taken(self.connection, name, identifier)

	def insert(self, event: StoredEvent) -> int:
		with transaction(self.connection):
			return queries.insert(self.connection, event)

	def update(self, identifier: int, event: StoredEvent) -> None:
		with transaction(self.connection):
			queries.update(self.connection, identifier, event)

	def calls_stream(self, sounds: list[int], banks: list[int], sequences: list[int]) -> bool:
		with transaction(self.connection):
			return list_queries.streams_called(self.connection, sounds, banks, sequences)

	def designated_by(self, identifier: int) -> DesignatedBy:
		with transaction(self.connection):
			return DesignatedBy(
				queries.events_with_fallback(self.connection, identifier),
				queries.streams_with_fallback(self.connection, identifier),
			)
