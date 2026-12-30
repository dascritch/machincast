"""L'adaptateur PostgreSQL du catalogue de l'intranet (https://github.com/dascritch/machincast/issues/1177).

Chaque opération ouvre sa connexion au rôle machincast_webserver, par la fonction reçue à la construction, et la
referme. Les requêtes et le mapping en objets métier sont dans machincast.webserver.queries.
"""

from collections.abc import Callable
from dataclasses import dataclass

import psycopg
from psycopg.rows import TupleRow

from machincast.webserver import queries
from machincast.webserver.catalogue_repository import (
	BankCard,
	BankSummary,
	EventCard,
	EventSummary,
	SequenceCard,
	SequenceSummary,
	SoundCard,
	SoundSummary,
)

Connection = psycopg.Connection[TupleRow]
Connect = Callable[[], Connection]


@dataclass(frozen=True)
class PostgresCatalogue:
	"""Le catalogue lu dans la base, une connexion par opération."""

	connect: Connect

	def sounds(self, after: int, limit: int) -> list[SoundSummary]:
		with self.connect() as connection:
			return queries.sound_page(connection, after, limit)

	def sound(self, identifier: int) -> SoundCard | None:
		with self.connect() as connection:
			return queries.sound_card(connection, identifier)

	def banks(self, after: int, limit: int) -> list[BankSummary]:
		with self.connect() as connection:
			return queries.bank_page(connection, after, limit)

	def bank(self, identifier: int) -> BankCard | None:
		with self.connect() as connection:
			return queries.bank_card(connection, identifier)

	def sequences(self, after: int, limit: int) -> list[SequenceSummary]:
		with self.connect() as connection:
			return queries.sequence_page(connection, after, limit)

	def sequence(self, identifier: int) -> SequenceCard | None:
		with self.connect() as connection:
			return queries.sequence_card(connection, identifier)

	def events(self, after: int, limit: int) -> list[EventSummary]:
		with self.connect() as connection:
			return queries.event_page(connection, after, limit)

	def event(self, identifier: int) -> EventCard | None:
		with self.connect() as connection:
			return queries.event_card(connection, identifier)
