"""Adaptateur PostgreSQL du port de l'ordonnanceur (https://github.com/dascritch/machincast/issues/773).

Façade : il délègue aux fonctions existantes (machincast.player.banks), sans changer le SQL. Le défaut de
l'ordonnanceur, qui reçoit la connexion de la lecture (machincast.database.open_connection).
"""

from collections.abc import Generator
from contextlib import contextmanager

import psycopg
from psycopg.rows import TupleRow

from machincast.player import banks


class PostgresRepository:
	def __init__(self, connection: psycopg.Connection[TupleRow]) -> None:
		self.connection = connection

	@contextmanager
	def transaction(self) -> Generator[None]:
		with self.connection.transaction():
			yield

	def has_no_repeat(self, bank: int) -> str | None:
		return banks.has_no_repeat(self.connection, bank)
