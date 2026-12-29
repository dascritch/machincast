"""L'adaptateur PostgreSQL de l'onglet Antenne (https://github.com/dascritch/machincast/issues/1159)."""

from dataclasses import dataclass

import psycopg
from psycopg.rows import TupleRow

from machincast.configuration import Metadata
from machincast.interface.airplay import WITHOUT_METADATA
from machincast.interface.cuts_postgres import PostgresCuts
from machincast.interface.insertions_postgres import PostgresInsertions
from machincast.interface.on_air_ports import OnAirPorts
from machincast.interface.on_air_repository import StoredPlan
from machincast.interface.plays_postgres import read_airplay
from machincast.interface.plays_repository import DisplayedPlay
from machincast.interface.plugin_questions_postgres import asking
from machincast.interface.queries import airplay, sounds
from machincast.interface.transaction_postgres import transaction


@dataclass(frozen=True)
class PostgresOnAir:
	connection: psycopg.Connection[TupleRow]
	metadata: Metadata = WITHOUT_METADATA
	"""Le masquage et le texte public de la configuration, pour le texte public de chaque passage."""

	def latest_plays(self, count: int) -> list[DisplayedPlay]:
		with transaction(self.connection):
			since = airplay.last_player_start(self.connection)
			return read_airplay(self.connection, since, count=count, metadata=self.metadata)

	def stored_plan(self, sound: int, bank: int | None) -> StoredPlan | None:
		with transaction(self.connection):
			return sounds.stored_plan(self.connection, bank, sound)


def on_air_ports(connection: psycopg.Connection[TupleRow], metadata: Metadata) -> OnAirPorts:
	"""Tous les ports de l'onglet Antenne, sur la connexion de l'interface."""
	return OnAirPorts(
		PostgresOnAir(connection, metadata),
		PostgresCuts(connection),
		PostgresInsertions(connection),
		asking(connection),
	)
