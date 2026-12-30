"""Adaptateur PostgreSQL du port de Machin prepare (https://github.com/dascritch/machincast/issues/372).

Chaque opération ouvre sa connexion à la base de production, sous le rôle de l'interface, et la referme ; seule la
remise à neuf passe par le compte propriétaire de la base, qui est celui de l'installateur.
"""

from pathlib import Path

import psycopg
from psycopg.rows import TupleRow

from machincast import backup
from machincast.configuration import Configuration
from machincast.database import Role, apply_migrations, open_connection, url_yoyo
from machincast.prepare import queries
from machincast.prepare.prepare_repository import ActiveFile, EventPlan, Plan, RepositoryError, StreamPlan

Connection = psycopg.Connection[TupleRow]


def _event(connection: Connection, event: EventPlan, banks: dict[str, int]) -> int:
	"""Crée l'événement et ses éléments ; son identifiant."""
	if event.night:
		identifier = queries.insert_night(connection, event.name, event.created_for, station_id=event.station_id)
	else:
		identifier = queries.insert_event(
			connection, event.name, event.priority, event.created_for, station_id=event.station_id
		)
	for position, item in enumerate(event.items, 1):
		if isinstance(item, StreamPlan):
			queries.add_stream(connection, identifier, position, item.name, item.url)
		else:
			queries.add_bank_item(connection, identifier, position, banks[item])
	return identifier


class PostgresRepository:
	"""Adaptateur PostgreSQL pour PrepareRepository."""

	def __init__(self, configuration: Configuration) -> None:
		self.configuration = configuration

	def _connect(self) -> Connection:
		database = self.configuration.database
		return open_connection(database.socket, database.production, Role.INTERFACE)

	def create(self, plan: Plan) -> None:
		try:
			with self._connect() as connection, connection.transaction():
				banks = {}
				for bank in plan.banks:
					banks[bank.bank.name] = queries.insert_bank(connection, bank.name, bank.bank)
					if bank.directory is not None:
						queries.add_directory(connection, banks[bank.bank.name], bank.directory)
				events = {event.created_for: _event(connection, event, banks) for event in plan.events}
				for event in plan.events:
					if event.fallback is not None:
						queries.set_stream_fallback(connection, events[event.created_for], events[event.fallback])
		except psycopg.Error as error:
			raise RepositoryError(str(error)) from error

	def is_fresh(self) -> bool:
		try:
			with self._connect() as connection:
				return queries.is_fresh(connection)
		except psycopg.Error:
			return False

	def active_files(self) -> list[ActiveFile]:
		try:
			with self._connect() as connection:
				return [ActiveFile(*row) for row in queries.active_files(connection)]
		except psycopg.Error as error:
			raise RepositoryError(str(error)) from error

	def _wipe(self) -> None:
		"""Le schéma public se recrée comme dans une base neuve, sans table, par le compte propriétaire de la base."""
		database = self.configuration.database
		with psycopg.connect(host=str(database.socket), dbname=database.production, autocommit=True) as connection:
			connection.execute("DROP SCHEMA public CASCADE")
			connection.execute("CREATE SCHEMA public AUTHORIZATION pg_database_owner")
			connection.execute("GRANT USAGE ON SCHEMA public TO PUBLIC")

	def _migrate(self) -> None:
		database = self.configuration.database
		apply_migrations(url_yoyo(database.socket, database.production))

	def start_over(self) -> None:
		try:
			self._wipe()
			self._migrate()
		except psycopg.Error as error:
			raise RepositoryError(str(error)) from error

	def restore(self, dump: Path) -> None:
		try:
			self._wipe()
			backup.restore(self.configuration, dump)
		except (backup.Refusal, psycopg.Error) as error:
			self.start_over()
			raise RepositoryError(str(error)) from error
