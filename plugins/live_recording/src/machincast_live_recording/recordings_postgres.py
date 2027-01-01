"""Adaptateur PostgreSQL du port de l'enregistrement du direct (https://github.com/dascritch/machincast/issues/733), au rôle de
Machin cast ou de l'interface. Machin cast lit les sonores et les paramètres, pas les feeds."""

from datetime import datetime
from typing import Any

import psycopg

from machincast import admin_queries
from machincast.player.saving import record
from machincast.shared import parameters
from machincast.shared.feed_access import NONE, stored
from machincast_live_recording.recordings import NAME, SCOPE, Settings, Source, settings_from

Connection = psycopg.Connection[Any]
FAILED = "recording failed"
"""La nature de l'incident au log, en anglais, comme celles du cœur."""


class PostgresRecordings:
	"""Le dépôt sur une connexion ouverte, dans la transaction de celui qui l'ouvre."""

	def __init__(self, connection: Connection) -> None:
		self._connection = connection

	def settings(self) -> Settings:
		found = parameters.read(self._connection, SCOPE, NAME, None)
		if found is None:
			return Settings()
		return settings_from(found.public)

	def write_settings(self, settings: Settings) -> None:
		parameters.write(self._connection, (SCOPE, NAME), settings.public(), {}, None)

	def feed_of(self, sound: int) -> int | None:
		line = self._connection.execute("SELECT feed_id FROM sounds WHERE id = %s", (sound,)).fetchone()
		if line is None:
			return None
		feed: int | None = line[0]
		return feed

	def sources(self) -> list[Source]:
		found = self._connection.execute("SELECT id, name, properties FROM feeds ORDER BY name").fetchall()
		return [Source(feed, name, stored(properties).kind != NONE) for feed, name, properties in found]

	def bank_directories(self) -> list[str]:
		return [str(directory) for (directory,) in admin_queries.bank_directories(self._connection)]

	def note_incident(self, message: str, instant: datetime) -> None:
		record(self._connection, "incident", FAILED, message, instant)
