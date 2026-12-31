"""Port du rappel des sauvegardes (https://github.com/dascritch/machincast/issues/828).

PostgresReminder (machincast_backup_reminder.reminder_postgres) le réalise ; la suite de contrat (tests/contrat) vérifie
aussi la doublure en mémoire.
"""

from typing import Protocol

from machincast_backup_reminder.reminder import Reminder


class ReminderRepository(Protocol):
	def reminder(self) -> Reminder:
		"""Les délais, et le silence demandé ; ceux d'origine si rien n'est enregistré."""
		...

	def keep(self, reminder: Reminder) -> None: ...
