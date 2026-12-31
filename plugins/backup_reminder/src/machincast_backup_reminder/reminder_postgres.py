"""Adaptateur PostgreSQL du port du rappel des sauvegardes (https://github.com/dascritch/machincast/issues/828) : un seul
paramètre de la table parameters du cœur (machincast.shared.parameters), que l'interface écrit sans droit
d'administrateur."""

from datetime import datetime
from typing import Any

import psycopg

from machincast.shared import parameters
from machincast_backup_reminder.reminder import LONGEST, SHORTEST, Reminder

Connection = psycopg.Connection[Any]
SCOPE = "backup_reminder"
NAME = "reminder"


def _days(value: object) -> int:
	"""Un délai qu'un déploiement a mal écrit reprend celui d'origine."""
	if (isinstance(value, int)) and (SHORTEST <= value <= LONGEST):
		return value
	return SHORTEST


def _instant(value: object) -> datetime | None:
	try:
		return datetime.fromisoformat(str(value)).astimezone()
	except ValueError:
		return None


class PostgresReminder:
	"""Le dépôt sur une connexion ouverte, dans la transaction de l'appelant."""

	def __init__(self, connection: Connection) -> None:
		self._connection = connection

	def reminder(self) -> Reminder:
		found = parameters.read(self._connection, SCOPE, NAME, None)
		if found is None:
			return Reminder()
		public = found.public
		return Reminder(_days(public.get("first")), _days(public.get("later")), _instant(public.get("silent_until")))

	def keep(self, reminder: Reminder) -> None:
		public: dict[str, Any] = {"first": reminder.first, "later": reminder.later}
		if reminder.silent_until is not None:
			public["silent_until"] = reminder.silent_until.isoformat()
		parameters.write(self._connection, (SCOPE, NAME), public, {}, None)
