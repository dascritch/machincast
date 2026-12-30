"""L'adaptateur PostgreSQL du tableau « Paramètres fins de lecture »
(https://github.com/dascritch/machincast/issues/1159)."""

from collections.abc import Mapping
from dataclasses import dataclass

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.fine_settings_repository import Edge, StoredSettings
from machincast.interface.queries import sounds as queries
from machincast.interface.transaction_postgres import transaction


@dataclass(frozen=True)
class PostgresFineSettings:
	connection: psycopg.Connection[TupleRow]

	def stored(self, sound: int) -> StoredSettings | None:
		with transaction(self.connection):
			return queries.fine_settings(self.connection, sound)

	def save(self, sound: int, columns: Mapping[str, object], points: Mapping[str, object]) -> None:
		edited = [name for name in columns if name != "silence_detection"]
		with transaction(self.connection):
			known = (queries.edited_fields(self.connection, sound)) or ([])
			kept = list(dict.fromkeys([*known, *edited]))
			queries.update_fields(self.connection, sound, columns, kept)
			queries.write_properties(self.connection, sound, points)

	def measure_silences_again(self, sound: int) -> None:
		with transaction(self.connection):
			queries.forget_edited(self.connection, sound, ["detected_start", "detected_end"])

	def without_crossfade(self, edge: Edge) -> int:
		with transaction(self.connection):
			return queries.files_without_crossfade(self.connection, edge)
