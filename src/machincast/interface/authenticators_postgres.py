"""L'adaptateur PostgreSQL de l'application d'authentification d'un compte
(https://github.com/dascritch/machincast/issues/1159)."""

from dataclasses import dataclass

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.queries import api_users as queries
from machincast.interface.transaction_postgres import transaction


@dataclass(frozen=True)
class PostgresAuthenticators:
	connection: psycopg.Connection[TupleRow]
	secrets_key: str | None
	"""La clé parameters.key, qui chiffre celle de l'application (https://github.com/dascritch/machincast/issues/1156)."""

	def ready(self) -> bool:
		return self.secrets_key is not None

	def set_up(self, account: int, secret: str) -> None:
		with transaction(self.connection):
			queries.set_authenticator(self.connection, account, secret, self.secrets_key)

	def remove(self, account: int) -> None:
		with transaction(self.connection):
			queries.remove_authenticator(self.connection, account)

	def forget_browsers(self, account: int) -> int:
		with transaction(self.connection):
			return queries.forget_browsers(self.connection, account)
