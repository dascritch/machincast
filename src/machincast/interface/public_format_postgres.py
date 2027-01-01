"""L'adaptateur PostgreSQL du format général du titrage public (https://github.com/dascritch/machincast/issues/170) :
un paramètre de la table parameters, que l'interface écrit sans droit d'administrateur."""

from dataclasses import dataclass

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.transaction_postgres import transaction
from machincast.shared import parameters, queries


@dataclass(frozen=True)
class PostgresPublicFormat:
	connection: psycopg.Connection[TupleRow]

	def sounds_format(self) -> str:
		with transaction(self.connection):
			return queries.sounds_format(self.connection)

	def keep_sounds_format(self, text: str) -> None:
		with transaction(self.connection):
			parameters.write(self.connection, queries.SOUNDS_FORMAT_PARAMETER, {"format": text}, {}, None)
