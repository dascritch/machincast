"""Adaptateur PostgreSQL du port du calendrier (https://github.com/dascritch/machincast/issues/911), au rôle de
l'interface : la grille et la semaine type du cœur, et les réglages du dernier export, un paramètre de la table parameters
(machincast.shared.parameters), portée SCOPE, sans secret, partagé par les postes de la station."""

from collections.abc import Mapping, Sequence
from datetime import date
from typing import Any

import psycopg

from machincast.interface.calendar_postgres import PostgresCalendar
from machincast.interface.plugin_questions_postgres import asking
from machincast.shared import parameters
from machincast.shared.grid import Event
from machincast.shared.grid_postgres import current_grid
from machincast.shared.public_text import fixed_name
from machincast_calendar.planning import TypicalBlock
from machincast_calendar.settings import Kept, from_stored

Connection = psycopg.Connection[Any]
SCOPE, NAME = "calendar", "export"


class PostgresPlanning:
	"""Le dépôt sur une connexion ouverte, dans la transaction de celui qui l'ouvre."""

	def __init__(self, connection: Connection) -> None:
		self._connection = connection

	def grid_with_deleted(self) -> list[Event]:
		return current_grid(self._connection).grid_with_deleted()

	def public_names(self) -> Mapping[int, str | None]:
		rows = self._connection.execute("SELECT id, public_name FROM events").fetchall()
		return {event: fixed_name(name) for event, name in rows}

	def typical_week(self, days: Sequence[date]) -> list[TypicalBlock]:
		"""Celle du calendrier de l'interface, dont les modules importent Qt : ils ne s'importent qu'ici."""
		from machincast.interface.calendar import typical_blocks
		from machincast.interface.lists import event_notes

		stored = PostgresCalendar(self._connection, current_grid(self._connection)).typical_week()
		found = []
		for block in typical_blocks(stored, event_notes(asking(self._connection)), list(days)):
			found.append(
				TypicalBlock(block.event, block.start, block.end, block.public_name, block.rhythm, block.share)
			)
		return found

	def kept(self) -> Kept:
		found = parameters.read(self._connection, SCOPE, NAME, None)
		if found is None:
			return Kept()
		return from_stored(found.public)

	def keep(self, kept: Kept) -> None:
		parameters.write(self._connection, (SCOPE, NAME), kept.stored(), {}, None)
