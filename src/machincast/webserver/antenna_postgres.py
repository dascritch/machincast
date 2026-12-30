"""L'adaptateur PostgreSQL de l'antenne passée de l'intranet (https://github.com/dascritch/machincast/issues/1177).

Chaque opération ouvre sa connexion au rôle machincast_webserver, par la fonction reçue à la construction, et la
referme. Les requêtes et le mapping en objets métier sont dans machincast.webserver.queries.
"""

from collections.abc import Callable
from dataclasses import dataclass

import psycopg
from psycopg.rows import TupleRow

from machincast.webserver import queries
from machincast.webserver.antenna_repository import INCIDENTS, PLAYS, Incident, PastPlay

Connection = psycopg.Connection[TupleRow]
Connect = Callable[[], Connection]


@dataclass(frozen=True)
class PostgresAntenna:
	"""L'antenne passée lue dans la base, une connexion par opération."""

	connect: Connect

	def incidents(self, count: int = INCIDENTS) -> list[Incident]:
		with self.connect() as connection:
			return queries.incidents(connection, count)

	def previous_plays(self, count: int = PLAYS) -> list[PastPlay]:
		with self.connect() as connection:
			return queries.previous_plays(connection, count)
