"""Adaptateur PostgreSQL du port de l'ordonnanceur (https://github.com/dascritch/machincast/issues/773).

Façade : il délègue aux fonctions existantes (machincast.player.banks, shared.grid_postgres, queries),
sans changer le SQL. Le défaut de l'ordonnanceur, qui reçoit la connexion de la lecture.
"""

from __future__ import annotations

from collections.abc import Collection, Generator
from contextlib import contextmanager
from typing import Any

import psycopg
from psycopg.rows import TupleRow

from machincast.conversion import boolean_or_none, integer_or_none, text_or_none
from machincast.player import banks, queries
from machincast.player.schedule_repository import Item
from machincast.player.sequences import Sequence, SequenceItem
from machincast.plugins.points import Points
from machincast.shared.grid import Event
from machincast.shared.grid_postgres import PostgresGrid
from machincast.shared.queries import sequence_name_taken


class PostgresRepository(PostgresGrid):
	"""Adaptateur PostgreSQL pour ScheduleRepository ; PostgresGrid lit la grille et les événements."""

	def __init__(self, connection: psycopg.Connection[TupleRow], points: Points | None) -> None:
		super().__init__(connection, points)
		self._known_grid: list[Event] = []
		self._known_version: str | None = None

	@contextmanager
	def transaction(self) -> Generator[None]:
		with self.connection.transaction():
			yield

	# Chaque lecture ferme sa transaction : sans elle, la connexion de la diffusion reste « idle in transaction », et
	# les passages et le log écrits ensuite ne sont jamais validés.

	def has_no_repeat(self, bank: int) -> str | None:
		with self.connection.transaction():
			return banks.has_no_repeat(self.connection, bank)

	def grid(self) -> list[Event]:
		"""La grille, relue seulement si elle a changé (https://github.com/dascritch/machincast/issues/1014) : un pas de la
		diffusion la demande plusieurs fois, vingt fois par seconde. Sa version se lit avant elle : un changement survenu
		entre les deux la fait relire à l'appel suivant."""
		with self.connection.transaction():
			version = queries.grid_version(self.connection)
			if version != self._known_version:
				self._known_grid = super().grid()
				self._known_version = version
		return list(self._known_grid)

	def items(self, event_id: int) -> list[Item]:
		with self.connection.transaction():
			lines = queries.event_items(self.connection, event_id)
		return _items(lines)

	def item(self, item_id: int) -> Item | None:
		with self.connection.transaction():
			lines = queries.event_item(self.connection, item_id)
		items = _items(lines)
		if items:
			return items[0]
		return None

	def grid_fingerprint(self) -> str:
		with self.connection.transaction():
			line = queries.grid_fingerprint(self.connection)
		if (line is None) or (line[0] is None):
			return ""
		return str(line[0])

	def name_taken(self, name: str, identifier: int | None) -> bool:
		with self.connection.transaction():
			return sequence_name_taken(self.connection, name, identifier)

	def sequence_name(self, sequence_id: int) -> str | None:
		with self.connection.transaction():
			line = queries.sequence_name(self.connection, sequence_id)
		if line is None:
			return None
		return text_or_none(line[0])

	def sequence(self, sequence_id: int) -> Sequence | None:
		"""La séquence et ses éléments dans leur ordre ; None si elle n'existe pas."""
		with self.connection.transaction():
			line = queries.sequence_name(self.connection, sequence_id)
			if line is None:
				return None
			lines = queries.sequence_items(self.connection, sequence_id)
		items = []
		for identifier, position, sound, bank in lines:
			items.append(
				SequenceItem(
					id=int(str(identifier)),
					sequence=sequence_id,
					position=int(str(position)),
					sound=integer_or_none(sound),
					bank=integer_or_none(bank),
				)
			)
		return Sequence(sequence_id, str(line[0]), items)

	def sequence_of_item(self, item_id: int) -> int | None:
		with self.connection.transaction():
			line = queries.sequence_of_item(self.connection, item_id)
		if line is None:
			return None
		return int(str(line[0]))

	def sequence_and_bank_names(self, sequence_id: int | None, bank_id: int | None) -> tuple[str | None, str | None]:
		with self.connection.transaction():
			line = queries.sequence_and_bank_names(self.connection, sequence_id, bank_id)
		if line is None:
			return (None, None)
		return (text_or_none(line[0]), text_or_none(line[1]))

	def event_properties(self, event_id: int) -> dict[str, Any]:
		with self.connection.transaction():
			return queries.event_properties(self.connection, event_id)

	def bank_properties(self, bank_id: int) -> dict[str, Any]:
		with self.connection.transaction():
			return queries.bank_properties(self.connection, bank_id)

	def banks_named(self, names: Collection[str]) -> dict[str, int]:
		with self.connection.transaction():
			return queries.banks_named(self.connection, list(names))

	def event_public_name(self, event_id: int) -> str | None:
		with self.connection.transaction():
			line = queries.event_public_name(self.connection, event_id)
		if line is None:
			return None
		return text_or_none(line[0])

	def present_sequence_name(self, sequence_id: int) -> str | None:
		with self.connection.transaction():
			line = queries.present_sequence_name(self.connection, sequence_id)
		if line is None:
			return None
		return text_or_none(line[0])

	def bank_name(self, bank_id: int | None) -> str | None:
		with self.connection.transaction():
			line = queries.bank_name(self.connection, bank_id)
		if line is None:
			return None
		return text_or_none(line[0])

	def feed_stream(self, feed_id: int | None) -> tuple[str, int | None] | None:
		with self.connection.transaction():
			line = queries.feed_stream(self.connection, feed_id)
		if line is None:
			return None
		name, stream = line
		return (str(name), integer_or_none(stream))

	def sequence_names(self, sequence_id: int) -> tuple[str | None, str | None]:
		with self.connection.transaction():
			line = queries.sequence_names(self.connection, sequence_id)
		if line is None:
			return (None, None)
		return (text_or_none(line[0]), text_or_none(line[1]))

	def public_context(
		self, event_id: int | None, sequence_id: int | None, bank_id: int | None, sound_id: int | None
	) -> tuple[str | None, str | None, str | None, bool | None, bool | None, bool | None, bool | None]:
		"""Les noms publics et le masquage des quatre niveaux ; des None pour ce qui n'existe pas."""
		with self.connection.transaction():
			line = queries.public_context(self.connection, event_id, sequence_id, bank_id, sound_id)
		if line is None:
			return (None, None, None, None, None, None, None)
		return (
			text_or_none(line[0]),
			text_or_none(line[1]),
			text_or_none(line[2]),
			boolean_or_none(line[3]),
			boolean_or_none(line[4]),
			boolean_or_none(line[5]),
			boolean_or_none(line[6]),
		)


def _items(lines: list[TupleRow]) -> list[Item]:
	items = []
	for identifier, position, sound, bank, sequence in lines:
		items.append(
			Item(
				id=int(str(identifier)),
				position=int(str(position)),
				sound=integer_or_none(sound),
				bank=integer_or_none(bank),
				sequence=integer_or_none(sequence),
			)
		)
	return items
