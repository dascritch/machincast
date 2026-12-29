"""L'adaptateur PostgreSQL de l'onglet Airplay (https://github.com/dascritch/machincast/issues/1159)."""

from dataclasses import dataclass, replace
from datetime import datetime

import psycopg
from psycopg.rows import TupleRow

from machincast.configuration import Metadata
from machincast.interface.airplay import WITHOUT_METADATA
from machincast.interface.kinds_postgres import PostgresKinds
from machincast.interface.plays_repository import DisplayedPlay
from machincast.interface.queries import airplay as queries
from machincast.interface.transaction_postgres import transaction
from machincast.player.outputs import Line, read_plays, shown_text


def read_airplay(
	connection: psycopg.Connection[TupleRow],
	since: datetime | None,
	*,
	count: int | None = None,
	until: datetime | None = None,
	metadata: Metadata = WITHOUT_METADATA,
) -> list[DisplayedPlay]:
	"""Passages commencés depuis cet instant, et jusqu'à until s'il est donné
	(https://github.com/dascritch/machincast/issues/629), ou les derniers, du plus récent au plus ancien ; count au plus. À
	appeler dans une transaction."""
	lines = queries.plays(connection, since, count, until)
	plays = []
	for line in lines:
		start, end, duration, without_incident, artist, title, event, sequence, bank, *cited = line
		*cited, public_name, event_hides, sequence_hides, bank_hides, sound_hides = cited
		hidings = (event_hides, sequence_hides, bank_hides, sound_hides)
		public_text = shown_text(artist, title, public_name, hidings, metadata)
		play = DisplayedPlay(start, end, duration, artist, title, event, sequence, bank, without_incident, *cited)
		plays.append(replace(play, public_text=public_text))
	return plays


@dataclass(frozen=True)
class PostgresPlays(PostgresKinds):
	metadata: Metadata = WITHOUT_METADATA
	"""Le masquage et le texte public de la configuration, pour le texte public de chaque passage."""

	def displayed_plays(self, since: datetime, until: datetime | None) -> list[DisplayedPlay]:
		with transaction(self.connection):
			return read_airplay(self.connection, since, until=until, metadata=self.metadata)

	def exported_plays(self, since: datetime, until: datetime | None) -> list[Line]:
		with transaction(self.connection):
			return read_plays(self.connection, None, since=since, until=until)
