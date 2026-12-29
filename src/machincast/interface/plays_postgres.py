"""L'adaptateur PostgreSQL de l'onglet Airplay (https://github.com/dascritch/machincast/issues/1159)."""

from dataclasses import dataclass
from datetime import datetime

from machincast.configuration import Metadata
from machincast.interface.airplay import WITHOUT_METADATA, read_airplay
from machincast.interface.kinds_postgres import PostgresKinds
from machincast.interface.plays_repository import DisplayedPlay
from machincast.interface.transaction_postgres import transaction
from machincast.player.outputs import Line, read_plays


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
