"""L'adaptateur PostgreSQL de l'état des sonores (https://github.com/dascritch/machincast/issues/1159)."""

from dataclasses import dataclass
from datetime import datetime

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.queries import groups as queries
from machincast.interface.sound_states_repository import Enabled
from machincast.interface.transaction_postgres import transaction


@dataclass(frozen=True)
class PostgresSoundStates:
	connection: psycopg.Connection[TupleRow]

	def ask_recheck(self, sounds: list[int]) -> list[int]:
		with transaction(self.connection):
			return queries.ask_recheck(self.connection, sounds)

	def later_among(self, sounds: list[int], instant: datetime) -> list[int]:
		with transaction(self.connection):
			return queries.later_among(self.connection, sounds, instant)

	def enable(self, sounds: list[int], instant: datetime) -> Enabled:
		with transaction(self.connection):
			asked = queries.ask_recheck(self.connection, sounds)
			queries.start_now(self.connection, sounds, instant)
			return Enabled(queries.enable(self.connection, sounds), asked)

	def wait(self, sounds: list[int], instant: datetime) -> list[int]:
		with transaction(self.connection):
			asked = queries.ask_recheck(self.connection, sounds)
			queries.start_later(self.connection, sounds, instant)
			return asked

	def disable(self, sounds: list[int]) -> int:
		with transaction(self.connection):
			return queries.disable(self.connection, sounds)

	def faulty(self, sounds: list[int]) -> int:
		with transaction(self.connection):
			return queries.defective(self.connection, sounds)
