"""Ce que le plugin signale à « Vérifier la grille… », du menu « Maintenance », par le point « interface.grid_check »
(https://github.com/dascritch/machincast/issues/703) : les choix faits à la main dans les prochains passages d'un
créneau en alternance, à venir, pour un jour qui n'est plus une session du créneau, ou d'une émission qui n'est plus
dans son alternance. Ils ne jouent plus ; la fenêtre les retire, après confirmation.
"""

from collections.abc import Callable
from datetime import date, datetime, timedelta

from machincast.i18n import short_date
from machincast.interface.grid_check import Remnant
from machincast.shared import grid
from machincast.shared.grid_postgres import current_grid
from machincast_alternation import queries, rotation
from machincast_alternation.queries import Connection
from machincast_alternation.texts import t


def _stale(event: grid.Event, alternation: rotation.Alternation, day: date, chosen: int) -> str | None:
	"""Pourquoi ce choix ne joue plus ; None s'il joue."""
	if grid.sessions(event, day, day + timedelta(days=1)) == []:
		return t("Choice of {day} in the alternation of “{slot}”, which no longer has a session that day")
	if chosen not in alternation.candidates:
		return t("Choice of {day} in the alternation of “{slot}”, for a show that is no longer in it")
	return None


def _remover(event: int, day: date) -> Callable[[Connection], None]:
	def remove(connection: Connection) -> None:
		"""Relit l'alternance, telle qu'en base, et n'en retire que ce choix."""
		found = rotation.read(queries.properties(connection, event))
		if found is None:
			return
		choices = dict(found.choices)
		choices.pop(day, None)
		queries.write(
			connection, event, rotation.Alternation(found.candidates, found.rotation, choices, found.mode).stored()
		)

	return remove


def remnants(connection: Connection, now: datetime) -> list[Remnant]:
	"""Les choix à venir qui ne jouent plus, par créneau puis par date."""
	today = grid.wall_hour(now).date()
	found = []
	for event in current_grid(connection).own_events():
		alternation = rotation.read(event.properties)
		if alternation is not None:
			for day, chosen in sorted(alternation.choices.items()):
				reason = None
				if day >= today:
					reason = _stale(event, alternation, day, chosen)
				if reason is not None:
					found.append(Remnant(reason.format(day=short_date(day), slot=event.name), _remover(event.id, day)))
	return found
