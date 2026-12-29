"""La connexion de l'interface à PostgreSQL, qui se remplace quand elle est perdue
(https://github.com/dascritch/machincast/issues/1229).

Les adaptateurs, la grille et les dépôts des plugins se construisent sur PostgresDatabaseLink.connection. Elle transmet
tout à la connexion du moment : une neuve sert aussitôt à tous, dépôts des sections de plugins déjà ouvertes compris."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import cast

import psycopg
from psycopg.rows import TupleRow

from machincast.plugins.repository import Unreachable

Connection = psycopg.Connection[TupleRow]


class PostgresDatabaseLink:
	def __init__(self, connect: Callable[[], Connection]) -> None:
		"""connect ouvre une connexion, sous le rôle de l'interface ; ce que lève la première n'est pas attrapé."""
		self._connect = connect
		self.current = self._fresh = connect()
		self.connection = cast(Connection, _Current(self))

	def lost(self) -> bool:
		return self.current.closed

	def open(self) -> None:
		try:
			self._fresh = self._connect()
		except psycopg.Error as error:
			raise Unreachable(str(error)) from error

	def replace(self) -> None:
		self.current = self._fresh


@dataclass(frozen=True)
class _Current:
	"""La connexion du moment, vue comme une seule."""

	link: PostgresDatabaseLink

	def __getattr__(self, name: str) -> object:
		return getattr(self.link.current, name)
