"""L'adaptateur PostgreSQL de la fiche d'un feed (https://github.com/dascritch/machincast/issues/1159). Lui seul chiffre
et déchiffre le secret de l'authentification (machincast.shared.feed_access)."""

from dataclasses import dataclass, field

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.feeds_repository import EditedFeed, StoredFeed
from machincast.interface.insertions_repository import Named
from machincast.interface.queries import feeds as queries
from machincast.interface.transaction_postgres import transaction
from machincast.shared.feed_access import (
	SCOPE,
	fallback_urls,
	stored,
	with_authentication,
	with_fallback_urls,
	without_key,
)
from machincast.shared.parameters import WrongSecretKey
from machincast.shared.result import Result
from machincast.shared.sealed import unseal


@dataclass(frozen=True)
class PostgresFeeds:
	connection: psycopg.Connection[TupleRow]
	secrets_key: str | None = field(repr=False)
	"""La clé parameters.key de machincast.toml, qui chiffre les secrets ; None sans elle."""

	def feed(self, identifier: int) -> StoredFeed | None:
		with transaction(self.connection):
			line = queries.read_feed(self.connection, identifier)
		if line is None:
			return None
		name, url, buffer, properties = line
		has_secret = stored(properties).sealed is not None
		return StoredFeed(name, url, buffer, without_key(properties), has_secret, fallback_urls(properties))

	def streams(self, identifier: int) -> list[Named]:
		with transaction(self.connection):
			return queries.streams(self.connection, identifier)

	def name_taken(self, name: str, identifier: int | None) -> bool:
		with transaction(self.connection):
			return queries.name_taken(self.connection, name, identifier)

	def insert(self, feed: EditedFeed) -> int:
		with transaction(self.connection):
			identifier = queries.insert(self.connection, feed.name, feed.url, feed.buffer)
			self._write_properties(identifier, feed)
			return identifier

	def update(self, identifier: int, feed: EditedFeed) -> None:
		with transaction(self.connection):
			queries.update(self.connection, identifier, feed.name, feed.url, feed.buffer)
			self._write_properties(identifier, feed)

	def secret(self, identifier: int) -> Result[str, WrongSecretKey]:
		with transaction(self.connection):
			sealed = stored(queries.properties(self.connection, identifier)).sealed
			return unseal(self.connection, sealed, self.secrets_key, SCOPE)

	def _write_properties(self, identifier: int, feed: EditedFeed) -> None:
		"""L'authentification et les adresses de secours, sans toucher aux autres propriétés."""
		current = queries.properties(self.connection, identifier)
		written = with_authentication(self.connection, current, feed.authentication, self.secrets_key)
		queries.write_properties(self.connection, identifier, with_fallback_urls(written, feed.fallback_urls))
