"""L'adaptateur PostgreSQL de la fiche d'un sonore (https://github.com/dascritch/machincast/issues/1159)."""

from dataclasses import dataclass
from datetime import datetime

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.insertions_repository import Named
from machincast.interface.queries import events as event_queries
from machincast.interface.queries import sounds as queries
from machincast.interface.sounds_repository import EditedSound, FeedChoice, StoredSound
from machincast.interface.transaction_postgres import transaction


@dataclass(frozen=True)
class PostgresSounds:
	connection: psycopg.Connection[TupleRow]

	def sound(self, identifier: int) -> StoredSound | None:
		with transaction(self.connection):
			return queries.read_sound(self.connection, identifier)

	def feeds(self) -> list[FeedChoice]:
		with transaction(self.connection):
			return queries.feeds(self.connection)

	def fallbacks(self) -> list[Named]:
		with transaction(self.connection):
			return event_queries.fallbacks(self.connection, None)

	def insert_stream(self, url: str | None, feed: int | None) -> int:
		with transaction(self.connection):
			return queries.insert_stream(self.connection, url, feed)

	def update(self, identifier: int, edited: EditedSound, instant: datetime) -> bool:
		with transaction(self.connection):
			known = queries.edited_fields(self.connection, identifier)
			if known is None:
				return False
			by_hand = list(dict.fromkeys([*known, *edited.by_hand]))
			queries.update_fields(self.connection, identifier, edited.fields, by_hand)
			queries.schedule(self.connection, identifier, instant)
			queries.write_properties(self.connection, identifier, edited.settings)
			return True

	def forget_edited(self, identifier: int, fields: list[str]) -> None:
		with transaction(self.connection):
			queries.forget_edited(self.connection, identifier, fields)
