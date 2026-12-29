"""La transaction des adaptateurs PostgreSQL de l'interface (https://github.com/dascritch/machincast/issues/1159)."""

from collections.abc import Iterator
from contextlib import contextmanager

import psycopg
from psycopg.rows import TupleRow

from machincast.plugins.repository_postgres import reaching


@contextmanager
def transaction(connection: psycopg.Connection[TupleRow]) -> Iterator[None]:
	"""Une transaction. Une base qui ne répond pas, ou qui refuse, lève Unreachable : l'écran ne connaît pas psycopg."""
	with reaching(), connection.transaction():
		yield
