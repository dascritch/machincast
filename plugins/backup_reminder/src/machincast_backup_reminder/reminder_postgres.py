"""Adaptateur PostgreSQL du port du rappel des sauvegardes (https://github.com/dascritch/machincast/issues/828) : un seul
paramètre de la table parameters du cœur (machincast.shared.parameters), que l'interface écrit sans droit
d'administrateur."""

from collections.abc import Mapping
from datetime import datetime
from typing import Any

import psycopg

from machincast.shared import parameters
from machincast_backup_reminder.reminder import LONG_AGO, Reminder

Connection = psycopg.Connection[Any]
SCOPE = "backup_reminder"
NAME = "reminder"


def _reminder(public: Mapping[str, Any]) -> Reminder:
	"""Un paramètre qu'un déploiement a mal écrit rend les réglages d'origine."""
	try:
		silent_until = datetime.fromisoformat(public.get("silent_until", LONG_AGO.isoformat())).astimezone()
		return Reminder(int(public["first"]), int(public["later"]), silent_until)
	except (KeyError, TypeError, ValueError):
		return Reminder()


class PostgresReminder:
	"""Le dépôt sur une connexion ouverte, dans la transaction de l'appelant."""

	def __init__(self, connection: Connection) -> None:
		self._connection = connection

	def reminder(self) -> Reminder:
		found = parameters.read(self._connection, SCOPE, NAME, None)
		if found is None:
			return Reminder()
		return _reminder(found.public)

	def keep(self, reminder: Reminder) -> None:
		public = {
			"first": reminder.first,
			"later": reminder.later,
			"silent_until": reminder.silent_until.isoformat(),
		}
		parameters.write(self._connection, (SCOPE, NAME), public, {}, None)
