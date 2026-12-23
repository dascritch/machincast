"""Ce que les scénarios règlent dans la fenêtre des préférences, imitée par tests.interface_steps : les réglages
qu'elle donne, et s'ils règlent quelque chose (https://github.com/dascritch/machincast/issues/793, sorti de
tests/interface_steps.py, qui ne dépasse pas 1500 lignes)."""

from typing import TYPE_CHECKING

from machincast.interface.preferences import Settings

if TYPE_CHECKING:
	from tests.interface_steps import Context


def adjusted_settings(interface: "Context", shown_list: Settings) -> Settings:
	"""Ce que le scénario règle, et pour le reste, ce que la fenêtre montrait."""
	on_air, preview, output = (interface.audio_settings) or ((shown_list.on_air, shown_list.preview, None))
	threshold = shown_list.silence_threshold
	if interface.rule_threshold is not None:
		threshold = interface.rule_threshold
	clipping = shown_list.clipping
	if interface.adjusted_clipping is not None:
		clipping = interface.adjusted_clipping
	icon = shown_list.icon
	if interface.adjusted_icon is not None:
		icon = interface.adjusted_icon[0]
	countdown = shown_list.next_countdown
	if interface.adjusted_countdown is not None:
		countdown = interface.adjusted_countdown[0]
	retention = shown_list.retention
	if interface.adjusted_retention is not None:
		retention = interface.adjusted_retention
	plugins = shown_list.plugins
	if interface.adjusted_plugins is not None:
		plugins = interface.adjusted_plugins
	return Settings(
		(interface.adjusted_preferences) or (shown_list.crossfades),
		on_air,
		preview,
		threshold,
		clipping,
		icon,
		retention,
		(interface.rule_dead_air) or (shown_list.dead_air),
		output,
		(interface.adjusted_table_rows) or (shown_list.table_rows),
		(interface.adjusted_daily) or (shown_list.daily),
		(interface.adjusted_backups) or (shown_list.backup_directory),
		*((interface.adjusted_notes) or ((shown_list.notes, shown_list.team_link))),
		(interface.adjusted_intranet) or (shown_list.intranet),
		plugins,
		next_countdown=countdown,
	)


def nothing_adjusted(interface: "Context") -> bool:
	"""Le scénario ne règle rien dans la fenêtre des préférences : elle est annulée."""
	adjusted = []
	for value in (
		interface.adjusted_preferences,
		interface.audio_settings,
		interface.rule_threshold,
		interface.rule_dead_air,
		interface.adjusted_retention,
		interface.adjusted_daily,
		interface.adjusted_backups,
		interface.adjusted_notes,
		interface.adjusted_table_rows,
		interface.adjusted_clipping,
		interface.adjusted_countdown,
		interface.adjusted_icon,
		interface.adjusted_intranet,
		interface.adjusted_plugins,
	):
		adjusted.append(value is not None)
	return not any(adjusted)
