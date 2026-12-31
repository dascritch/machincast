"""Les règles du rappel (https://github.com/dascritch/machincast/issues/828) : le dernier export de chaque sorte, et ceux à refaire.
Ni Qt, ni base."""

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta

DATABASE = "sql"
PARAMETERS = "toml"
"""Les deux sortes d'export, par l'extension de leur fichier."""
DATED = re.compile(r"-(\d{4}-\d\d-\d\dT\d\d-\d\d-\d\d)\.(sql|toml)$")
"""La fin du nom d'un export : sa date, à l'heure du poste, et sa sorte."""
SHORTEST = 30
LONGEST = 90
"""Les jours d'un délai, au moins et au plus."""


@dataclass(frozen=True)
class Reminder:
	"""Quand rappeler."""

	first: int = SHORTEST
	"""Les jours après un export au bout desquels il est à refaire."""
	later: int = SHORTEST
	"""Les jours de silence d'un rappel remis à plus tard."""
	silent_until: datetime | None = None
	"""Rien ne se rappelle avant cet instant ; None, aucun silence demandé."""

	def silent(self, now: datetime) -> bool:
		return (self.silent_until is not None) and (now < self.silent_until)


def last_exports(paths: Iterable[str]) -> dict[str, datetime]:
	"""Le dernier export de chaque sorte, d'après les noms de la liste des fichiers créés par MachinCast : un export
	déplacé hors du poste compte encore."""
	found: dict[str, datetime] = {}
	for name in filter(None, map(DATED.search, paths)):
		date = datetime.strptime(name[1], "%Y-%m-%dT%H-%M-%S").astimezone()
		found[name[2]] = max(date, found.get(name[2], date))
	return found


def overdue(exports: Mapping[str, datetime], days: int, now: datetime) -> list[str]:
	"""Les sortes d'export à refaire : jamais fait, ou fait il y a ce nombre de jours ou plus."""
	limit = now - timedelta(days=days)
	return [kind for kind in (DATABASE, PARAMETERS) if exports.get(kind, limit) <= limit]
