"""L'adaptateur PostgreSQL de ce qui peut entrer dans la liste d'une séquence ou d'un événement
(https://github.com/dascritch/machincast/issues/1159)."""

from dataclasses import dataclass

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.elements_repository import ListedElement, ListedFeed, ListedSound
from machincast.interface.queries import items as queries
from machincast.interface.transaction_postgres import transaction


@dataclass(frozen=True)
class PostgresElements:
	connection: psycopg.Connection[TupleRow]

	def listed(self, category: str, identifiers: list[int]) -> list[ListedElement]:
		with transaction(self.connection):
			return queries.listed(self.connection, category, identifiers)

	def sounds_per_file(self, files: list[str]) -> list[ListedSound]:
		with transaction(self.connection):
			return queries.sounds_per_file(self.connection, files)

	def existing(self, category: str, identifiers: list[int]) -> set[int]:
		with transaction(self.connection):
			return queries.existing(self.connection, category, identifiers)

	def feed(self, feed: int) -> ListedFeed | None:
		with transaction(self.connection):
			return queries.listed_feed(self.connection, feed)

	def add_stream(self, feed: int, name: str) -> int:
		with transaction(self.connection):
			return queries.create_feed_stream(self.connection, feed, name)

	def offered(self) -> frozenset[str]:
		with transaction(self.connection):
			return queries.offered(self.connection)

	def no_repeat_banks(self) -> dict[int, str]:
		with transaction(self.connection):
			return queries.no_repeat_banks(self.connection)
