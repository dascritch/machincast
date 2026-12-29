"""Ce que lève un dépôt PostgreSQL, du cœur ou d'un plugin, quand la base ne suit pas (machincast.plugins.repository)."""

from collections.abc import Iterator
from contextlib import contextmanager

import psycopg

from machincast.plugins.repository import Unreachable


@contextmanager
def reaching() -> Iterator[None]:
	"""Une base qui ne répond pas, ou qui refuse, y lève Unreachable : qui se sert du dépôt ne connaît pas psycopg."""
	try:
		yield
	except psycopg.Error as error:
		raise Unreachable(str(error)) from error
