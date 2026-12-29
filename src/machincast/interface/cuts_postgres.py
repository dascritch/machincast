"""L'adaptateur PostgreSQL des coupures de l'antenne (https://github.com/dascritch/machincast/issues/1159)."""

from dataclasses import dataclass

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.cuts_repository import Fallback, FeedStream
from machincast.interface.queries import events, feeds
from machincast.interface.transaction_postgres import transaction


@dataclass(frozen=True)
class PostgresCuts:
	connection: psycopg.Connection[TupleRow]

	def fallback_events(self) -> list[Fallback]:
		with transaction(self.connection):
			return events.fallback_events(self.connection)

	def feed_stream(self, feed: int) -> FeedStream:
		with transaction(self.connection):
			return feeds.stream(self.connection, feed)
