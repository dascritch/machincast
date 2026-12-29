"""L'adaptateur PostgreSQL des comptes de l'intranet et de l'API (https://github.com/dascritch/machincast/issues/1159)."""

from dataclasses import dataclass

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.accounts_repository import User
from machincast.interface.queries import api_users as queries
from machincast.interface.transaction_postgres import transaction


@dataclass(frozen=True)
class PostgresAccounts:
	connection: psycopg.Connection[TupleRow]

	def accounts(self) -> list[User]:
		with transaction(self.connection):
			return queries.users(self.connection)

	def name_taken(self, name: str) -> bool:
		with transaction(self.connection):
			return queries.name_taken(self.connection, name)

	def create(self, name: str, password_hash: str, role: str) -> int:
		with transaction(self.connection):
			return queries.create(self.connection, name, password_hash, role)

	def set_role(self, account: int, role: str) -> None:
		with transaction(self.connection):
			queries.set_role(self.connection, account, role)

	def set_password(self, account: int, password_hash: str) -> int:
		with transaction(self.connection):
			return queries.set_password(self.connection, account, password_hash)

	def disable(self, account: int) -> int:
		with transaction(self.connection):
			return queries.disable(self.connection, account)

	def enable(self, account: int) -> None:
		with transaction(self.connection):
			queries.enable(self.connection, account)

	def delete(self, account: int) -> None:
		with transaction(self.connection):
			queries.delete(self.connection, account)
