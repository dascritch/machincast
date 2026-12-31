"""Le bandeau du rappel, dans Machin interface (https://github.com/dascritch/machincast/issues/828), par le point
« interface.banners », demandé chaque seconde : la liste des fichiers créés par MachinCast se relit à chaque fois, pour
qu'un export refait l'efface aussitôt ; les délais ne se lisent en base qu'une fois."""

import logging
from collections.abc import Callable, Iterable, Mapping
from dataclasses import replace
from datetime import datetime, timedelta
from typing import Any

from machincast import created_files
from machincast.clock import Clock, SystemClock
from machincast.interface import control, parameters_export
from machincast.interface.plugin_banners import Banner
from machincast.plugins.repository import Opener, Unreachable
from machincast_backup_reminder.reminder import DATABASE, PARAMETERS, Reminder, last_exports, overdue
from machincast_backup_reminder.reminder_repository import ReminderRepository
from machincast_backup_reminder.texts import age, t

log = logging.getLogger(__name__)
ENTRIES = {DATABASE: control.EXPORT, PARAMETERS: parameters_export.TITLE}
"""L'entrée du menu « Maintenance » qui le refait."""


class Watch:
	def __init__(
		self,
		open_reminder: Opener[ReminderRepository],
		clock: Clock | None = None,
		paths: Callable[[], Iterable[str]] = created_files.paths,
	) -> None:
		self.open_reminder = open_reminder
		self.clock = (clock) or (SystemClock())
		self.paths = paths
		self._reminder: Reminder | None = None

	def reminder(self) -> Reminder:
		"""Lu une fois, puis gardé ; lève Unreachable."""
		if self._reminder is None:
			with self.open_reminder() as repository:
				self._reminder = repository.reminder()
		return self._reminder

	def keep(self, reminder: Reminder) -> None:
		"""Lève Unreachable, sans rien changer."""
		with self.open_reminder() as repository:
			repository.keep(reminder)
		self._reminder = reminder

	def exports(self) -> dict[str, datetime]:
		return last_exports(self.paths())

	def banners(self, _data: Mapping[str, Any]) -> list[Banner]:
		now = self.clock.now()
		try:
			reminder = self.reminder()
		except Unreachable:
			return []
		exports = self.exports()
		kinds = overdue(exports, reminder.first, now)
		if (kinds == []) or (reminder.silent(now)):
			return []
		ages = t("; ").join(age(exports, kind, now) for kind in kinds)
		entries = ", ".join(t("“{entry}”").format(entry=ENTRIES[kind]) for kind in kinds)
		text = t("Backup to redo ({ages}). “Maintenance” menu: {entries}. Also copy your sounds off this computer.")
		return [Banner(text.format(ages=ages, entries=entries), ((t("Remind me later"), self.later),))]

	def later(self) -> None:
		try:
			reminder = self.reminder()
			until = self.clock.now() + timedelta(days=reminder.later)
			self.keep(replace(reminder, silent_until=until))
		except Unreachable as error:
			log.error(t("Backup reminder: {error}").format(error=error))
