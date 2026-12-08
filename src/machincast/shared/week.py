"""Le premier jour de la semaine : le lundi ou le dimanche (https://github.com/dascritch/machincast/issues/762).

Le réglage first_day de la section [grid] de machincast.toml le dit pour tous les binaires : « system », par défaut,
prend celui de la locale du poste (LC_TIME), « monday » ou « sunday » l'imposent. La locale C ou POSIX, celle d'un
service sans locale, ne dit rien : glibc y prend le dimanche américain, MachinCast le lundi, celui de la norme ISO 8601.

Chaque binaire le règle à son démarrage (configure), et à chaque relecture de sa configuration ; first() le donne,
dans la numérotation de datetime.weekday() : 0 le lundi, 6 le dimanche. Sans configure, comme dans un scénario qui ne
le règle pas, c'est le lundi.
"""

import functools
import re
import subprocess
from datetime import date, timedelta

SYSTEM, MONDAY, SUNDAY = "system", "monday", "sunday"
FIRST_DAYS = (SYSTEM, MONDAY, SUNDAY)
"""Les valeurs de [grid] first_day."""
WEEK = 7
WEEKDAYS = {MONDAY: 0, SUNDAY: 6}
"""Le jour d'un réglage, dans la numérotation de datetime.weekday()."""
SILENT_LOCALES = re.compile(r"^(C|POSIX)([._@].*)?$")
"""Les locales qui ne disent pas le premier jour de la semaine."""
LOCALE_TIMEOUT = 5.0

_first = WEEKDAYS[MONDAY]


def first_from_locale(lc_time: str, keywords: str) -> int:
	"""Le premier jour de la semaine d'une locale LC_TIME, d'après « locale -k first_weekday week-1stday » : le jour de
	week-1stday (19971130, un dimanche, pour glibc) avancé de first_weekday - 1 ; le lundi pour une locale qui ne dit
	rien, ou une sortie illisible."""
	if SILENT_LOCALES.match(lc_time.strip().strip('"')) is not None:
		return WEEKDAYS[MONDAY]
	values = {}
	for line in keywords.splitlines():
		name, _separator, value = line.partition("=")
		values[name.strip()] = value.strip().strip('"')
	rank = values.get("first_weekday", "")
	origin = values.get("week-1stday", "")
	if (not rank.isdigit()) or (re.fullmatch(r"\d{8}", origin) is None):
		return WEEKDAYS[MONDAY]
	try:
		day = date(int(origin[:4]), int(origin[4:6]), int(origin[6:]))
	except ValueError:
		return WEEKDAYS[MONDAY]
	return (day.weekday() + int(rank) - 1) % WEEK


def _locale(*arguments: str) -> str:
	try:
		completed = subprocess.run(
			["locale", *arguments], capture_output=True, text=True, timeout=LOCALE_TIMEOUT, check=False
		)
	except (OSError, subprocess.SubprocessError):
		return ""
	return completed.stdout


@functools.cache
def system_first() -> int:
	"""Le premier jour de la semaine de la locale du poste, celle du compte qui lance le binaire ; lue une seule fois."""
	lc_time = ""
	for line in _locale().splitlines():
		name, _separator, value = line.partition("=")
		if name == "LC_TIME":
			lc_time = value
	return first_from_locale(lc_time, _locale("-k", "first_weekday", "week-1stday"))


def resolve(setting: str) -> int:
	"""Le premier jour d'un réglage first_day : celui qu'il impose, ou celui de la locale du poste."""
	if setting in WEEKDAYS:
		return WEEKDAYS[setting]
	return system_first()


def configure(setting: str) -> None:
	"""Règle le premier jour de la semaine de ce binaire, d'après [grid] first_day."""
	global _first
	_first = resolve(setting)


def first() -> int:
	"""Le premier jour de la semaine, 0 le lundi ou 6 le dimanche."""
	return _first


def start(day: date) -> date:
	"""Le premier jour de la semaine de ce jour."""
	return day - timedelta(days=(day.weekday() - _first) % WEEK)


def last(day: date) -> date:
	"""Le dernier jour de la semaine de ce jour."""
	return start(day) + timedelta(days=WEEK - 1)


def ordered_days() -> list[int]:
	"""Les jours de la semaine dans l'ordre d'affichage, dans la numérotation de datetime.weekday()."""
	found = []
	for offset in range(WEEK):
		found.append((_first + offset) % WEEK)
	return found
