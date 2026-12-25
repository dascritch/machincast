"""Le calendrier de l'intranet (https://github.com/dascritch/machincast/issues/542).

Les occurrences des événements d'une période, d'après la grille (machincast.shared.grid.plan), passées comme à
venir, même celles d'un événement supprimé d'avant sa suppression, et même celles qu'un événement de priorité plus
haute couvre (une émission sous un spécial) : `on_air` dit les moments où chacune serait à l'antenne, vide pour une
occurrence couverte entièrement (`covered`) ; une session sautée (`skipped`) ne joue rien.

En JSON, pour /api/v1/calendar, et en HTML hCalendar, pour /api/v1/calendar?format=html : chaque occurrence est un
`vevent` (`h-event`), son nom en `summary`, ses heures en `dtstart` et `dtend`, sa priorité en `category`. La page
/calendar les montre en grille horaire, toujours en hCalendar (machincast.webserver.hour_grid,
https://github.com/dascritch/machincast/issues/580).

Les heures sont celles du poste, avec leur décalage horaire.
"""

from datetime import date, datetime, time, timedelta
from typing import Any
from urllib.parse import parse_qs

from machincast.i18n import _
from machincast.shared import week as weeks
from machincast.shared.colours import event_colour
from machincast.shared.grid import DAY_NAMES, Planned, Priority, plan
from machincast.shared.grid_postgres import current_grid
from machincast.webserver import rendering
from machincast.webserver.queries import Connection

ONE_DAY = timedelta(days=1)
WEEK = 7
MAXIMUM_DAYS = 62
"""Jours d'une période au plus, pour l'API."""
PRIORITIES = {
	Priority.BREAKING: _("breaking"),
	Priority.SPECIAL: _("special"),
	Priority.SHOW: _("show"),
	Priority.BACKGROUND_PROGRAMMING: _("background programming"),
	Priority.FALLBACK: _("fallback"),
}


def midnight(day: date) -> datetime:
	"""Minuit au début de day, à l'heure du poste."""
	return datetime.combine(day, time()).astimezone()


def opening(day: date, day_start: int = 0) -> datetime:
	"""Le début d'un jour du calendrier, à l'heure du poste : minuit, ou l'heure où commence un jour de la page
	/calendar (https://github.com/dascritch/machincast/issues/787)."""
	return datetime.combine(day, time(day_start)).astimezone()


def week_start(day: date) -> date:
	"""Le premier jour de la semaine de day, lundi ou dimanche (https://github.com/dascritch/machincast/issues/762)."""
	return weeks.start(day)


def _date(given: dict[str, list[str]], name: str) -> date | None:
	values = given.get(name)
	if values is None:
		return None
	return date.fromisoformat(values[0])


def period(query: str, today: date) -> tuple[date, date] | None:
	"""Les jours [from, to[ de l'API, la semaine de today par défaut ; None si illisibles, à l'envers, ou plus
	longs que MAXIMUM_DAYS."""
	given = parse_qs(query)
	try:
		first = _date(given, "from")
		last = _date(given, "to")
	except ValueError:
		return None
	if first is None:
		first = week_start(today)
	if last is None:
		last = first + timedelta(days=WEEK)
	if (last <= first) or ((last - first).days > MAXIMUM_DAYS):
		return None
	return first, last


def week(query: str, today: date) -> date:
	"""Le premier jour de la semaine demandée à la page, ?week=<un jour de la semaine> ; celle de today sinon."""
	given = parse_qs(query)
	try:
		found = _date(given, "week")
	except ValueError:
		found = None
	if found is None:
		found = today
	return week_start(found)


def details(query: str) -> bool:
	"""?details=1 : les blocs de la page /calendar disent aussi leurs heures et leur priorité
	(https://github.com/dascritch/machincast/issues/717)."""
	return parse_qs(query).get("details") == ["1"]


def entries(connection: Connection, first: date, last: date, *, day_start: int = 0) -> list[dict[str, Any]]:
	"""Les occurrences qui touchent les jours [first, last[, dans l'ordre de leur début ; des jours qui commencent à
	day_start, pour la page /calendar (https://github.com/dascritch/machincast/issues/787), à minuit pour l'API."""
	with connection.transaction():
		grid = current_grid(connection).grid_with_deleted()
	found = []
	for planned in plan(grid, opening(first, day_start), opening(last, day_start), day_start):
		found.append(_entry(planned))
	return found


def _entry(planned: Planned) -> dict[str, Any]:
	event = planned.occurrence.event
	on_air = []
	for begins, ends in planned.plays:
		on_air.append({"start": begins.astimezone(), "end": ends.astimezone()})
	return {
		"id": event.id,
		"name": event.name,
		"priority": str(event.priority),
		# La couleur qu'un plugin donne à l'événement, ou à sa priorité ; None sans plugin
		# (https://github.com/dascritch/machincast/issues/635).
		"colour": event_colour(event.id, str(event.priority)),
		"start": planned.start.astimezone(),
		"end": planned.end.astimezone(),
		"on_air": on_air,
		"covered": (on_air == []) and (not planned.skipped),
		"skipped": planned.skipped,
		"deleted": event.deleted_at is not None,
		# À l'horaire défini : ni un fil musical permanent, ni une occurrence sans fin, ni un secours
		# (https://github.com/dascritch/machincast/issues/599).
		"defined": (event.start is not None) and (event.end is not None) and (event.priority != Priority.FALLBACK),
	}


def hour(moment: datetime) -> str:
	"""« 07:45 », à l'heure de moment."""
	return f"{moment.hour:02d}:{moment.minute:02d}"


def end_hour(start: datetime, end: datetime) -> str:
	"""La fin, « 24:00 » à minuit le jour d'après le début."""
	if (end.date() > start.date()) and (end.time() == time()):
		return "24:00"
	return hour(end)


def _classes(entry: dict[str, Any], kind: str) -> str:
	"""Les classes d'une occurrence : hCalendar, sa priorité, couverte, sautée."""
	classes = [kind, "h-event", entry["priority"]]
	if entry["covered"]:
		classes.append("couvert")
	if entry["skipped"]:
		classes.append("saute")
	return " ".join(classes)


def label(entry: dict[str, Any]) -> str:
	"""La priorité d'une occurrence, telle que l'écrit le calendrier."""
	return PRIORITIES.get(Priority(entry["priority"]), str(entry["priority"]))


def timing(start: datetime, end: datetime) -> dict[str, str]:
	"""Les heures d'une occurrence, pour la macro hours de hcalendar.html.jinja."""
	return {
		"start_iso": start.isoformat(),
		"start": hour(start),
		"end_iso": end.isoformat(),
		"end": end_hour(start, end),
	}


def vevent(entry: dict[str, Any], start: datetime, end: datetime) -> dict[str, Any]:
	"""Une occurrence en hCalendar, entre start et end, pour la macro vevent de hcalendar.html.jinja."""
	return {"classes": _classes(entry, "vevent"), "entry": entry, "label": label(entry), **timing(start, end)}


def hcalendar(found: list[dict[str, Any]]) -> str:
	"""Les occurrences, en une liste hCalendar, du gabarit vcalendar.html.jinja
	(https://github.com/dascritch/machincast/issues/736)."""
	events = []
	for entry in found:
		events.append(vevent(entry, entry["start"], entry["end"]))
	return rendering.render("vcalendar.html.jinja", events=events)


def day_title(day: date) -> str:
	return f"{DAY_NAMES[day.weekday()]} {day.day:02d}/{day.month:02d}"
