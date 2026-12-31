"""Doublure en mémoire du port du rappel des sauvegardes (machincast_backup_reminder.reminder_repository), pour tester son
bandeau et sa fenêtre sans PostgreSQL (https://github.com/dascritch/machincast/issues/828)."""

from collections.abc import Iterator
from contextlib import contextmanager

from machincast_backup_reminder.reminder import Reminder
from machincast_backup_reminder.reminder_repository import ReminderRepository

from machincast.plugins.repository import Unreachable


class InMemoryReminder:
	"""D'abord les délais d'origine, sans silence demandé."""

	def __init__(self) -> None:
		self.kept = Reminder()
		self.reachable = True

	def reminder(self) -> Reminder:
		return self.kept

	def keep(self, reminder: Reminder) -> None:
		self.kept = reminder

	@contextmanager
	def opened(self) -> Iterator[ReminderRepository]:
		"""Le dépôt, comme l'ouvre le cœur (machincast.plugins.repository)."""
		if not self.reachable:
			raise Unreachable("connexion refusée")
		yield self
