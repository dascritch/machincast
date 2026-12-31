"""Le rappel des sauvegardes d'un plan de reprise d'activité (https://github.com/dascritch/machincast/issues/828).

- Dans Machin interface, un bandeau au-dessus des onglets quand le dernier export de la base ou des paramètres est trop
  vieux, avec de quoi le remettre à plus tard (machincast_backup_reminder.watch), et la fenêtre du plugin, menu
  « Plugins », qui dit les derniers exports et règle les délais (machincast_backup_reminder.settings).

Le plugin ne sauvegarde rien lui-même : il recommande les entrées du menu « Maintenance ».
"""

from machincast.plugins import Plugin
from machincast_backup_reminder.reminder_postgres import PostgresReminder


def register(plugin: Plugin) -> None:
	"""S'abonne aux points de Machin interface, le seul binaire où il agit, et qui importe Qt."""
	if plugin.context.executable == "Machin_interface":
		from machincast_backup_reminder.settings import ReminderSettings
		from machincast_backup_reminder.watch import Watch

		watch = Watch(plugin.repository(PostgresReminder))
		plugin.on("interface.banners", watch.banners)
		plugin.on("interface.plugin_window", lambda data: ReminderSettings(watch, data.get("parent")))
