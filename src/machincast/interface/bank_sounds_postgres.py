"""L'adaptateur PostgreSQL des sonores d'une banque (https://github.com/dascritch/machincast/issues/1159)."""

from dataclasses import dataclass

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.bank_sounds_repository import BankPage, BankSound
from machincast.interface.queries import banks as queries
from machincast.interface.transaction_postgres import transaction


@dataclass(frozen=True)
class PostgresBankSounds:
	connection: psycopg.Connection[TupleRow]

	def page(self, bank: int, after: int, limit: int | None) -> BankPage:
		with transaction(self.connection):
			return queries.page(self.connection, bank, after, limit)

	def by_identifier(self, sounds: list[int]) -> list[BankSound]:
		with transaction(self.connection):
			return queries.sounds_by_identifier(self.connection, sounds)

	def by_file(self, files: list[str]) -> list[BankSound]:
		with transaction(self.connection):
			return queries.sounds_by_location(self.connection, files)

	def locked(self, bank: int) -> list[int]:
		with transaction(self.connection):
			return queries.locked_sounds(self.connection, bank)

	def existing(self, sounds: list[int]) -> set[int]:
		with transaction(self.connection):
			return queries.existing_sounds(self.connection, sounds)

	def keep(self, bank: int, sounds: list[int]) -> None:
		with transaction(self.connection):
			queries.keep_sounds(self.connection, bank, sounds)

	def place(self, bank: int, sounds: list[int], after: int) -> None:
		with transaction(self.connection):
			queries.place_sounds(self.connection, bank, sounds, after)
