"""L'adaptateur PostgreSQL de la fenêtre de pré-écoute (https://github.com/dascritch/machincast/issues/1159)."""

import logging
from dataclasses import dataclass, replace

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.preview_repository import StoredSource
from machincast.interface.queries import sounds as queries
from machincast.interface.transaction_postgres import transaction
from machincast.shared.feed_access import Authentication, fallback_urls, read_authentication, without_key
from machincast.shared.result import Err, Ok

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class PostgresPreview:
	connection: psycopg.Connection[TupleRow]
	secrets_key: str | None = None
	"""La clé parameters.key, qui déchiffre l'authentification d'un feed (https://github.com/dascritch/machincast/issues/804)."""

	def stored(self, sound: int) -> StoredSource | None:
		with transaction(self.connection):
			line = queries.preview_row(self.connection, sound)
			if line is None:
				return None
			*columns, properties = line
			authentication = self._authentication(properties)
			stored = StoredSource(*columns)
			return replace(stored, authentication=authentication, fallback_urls=fallback_urls(properties))

	def _authentication(self, properties: object) -> Authentication | None:
		"""Celle du feed, sans son secret si la clé ne le déchiffre pas."""
		match read_authentication(self.connection, properties, self.secrets_key):
			case Ok(value=found):
				return found
			case Err(error=error):
				log.warning(str(error))
				return without_key(properties)
