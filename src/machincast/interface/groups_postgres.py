"""L'adaptateur PostgreSQL des actions sur une sélection (https://github.com/dascritch/machincast/issues/1159)."""

from dataclasses import dataclass

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.groups_repository import Moved
from machincast.interface.queries import groups as queries
from machincast.interface.transaction_postgres import transaction


@dataclass(frozen=True)
class PostgresGroups:
	connection: psycopg.Connection[TupleRow]

	def banks_of(self, sounds: list[int]) -> list[int]:
		with transaction(self.connection):
			return queries.sound_banks(self.connection, sounds)

	def bank_names(self, banks: list[int]) -> list[str]:
		with transaction(self.connection):
			return queries.bank_names(self.connection, banks)

	def add(self, sounds: list[int], banks: list[int]) -> Moved:
		with transaction(self.connection):
			queries.lock_banks(self.connection, banks)
			return queries.add_to_banks(self.connection, sounds, banks)

	def remove(self, sounds: list[int], banks: list[int]) -> Moved:
		with transaction(self.connection):
			removed = queries.remove_from_banks(self.connection, sounds, banks)
			queries.tighten(self.connection, banks)
			return removed

	def ask_audit(self, sounds: list[int]) -> int:
		with transaction(self.connection):
			return queries.ask_audit(self.connection, sounds)

	def ask_bank_audit(self, banks: list[int]) -> int:
		with transaction(self.connection):
			return queries.ask_bank_audit(self.connection, banks)

	def hide(self, banks: list[int], *, value: bool | None) -> int:
		with transaction(self.connection):
			return queries.hide(self.connection, banks, value=value)
