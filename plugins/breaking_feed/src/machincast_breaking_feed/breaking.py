"""Les règles de l'imprévu vers un feed (https://github.com/dascritch/machincast/issues/473) : son nom interne, et la
prochaine émission, qui peut le terminer. Ni base, ni Qt."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import datetime

from machincast.shared import grid
from machincast.shared.grid import Priority

KEY = "breaking_feed"
"""La clé du plugin dans les propriétés d'un événement : la marque de ses imprévus."""
SHOWS = (Priority.SHOW, Priority.SPECIAL)
"""Ce qu'est la prochaine émission : une émission ou un spécial."""
NAME = "Breaking feed {start}"
"""Le nom interne d'un imprévu : la date et l'heure ISO de son début, à la seconde."""


@dataclass(frozen=True)
class Feed:
	id: int
	name: str
	address: str
	buffer: float
	"""Sa mémoire tampon, en secondes."""


@dataclass(frozen=True)
class Breaking:
	"""Un imprévu à créer, d'une seule occurrence, dont la liste est le stream du feed."""

	name: str
	public_name: str | None
	start: datetime
	end: datetime | None
	"""Sans fin, il dure jusqu'à la coupure du feed."""
	feed: Feed


def next_show(events: Iterable[grid.Event], now: datetime) -> tuple[str, datetime] | None:
	"""Le nom et le début de la prochaine émission, dans les sept jours ; None sans elle."""
	following = grid.following_event([event for event in events if event.priority in SHOWS], now)
	if (following is None) or (following.start is None):
		return None
	return following.event.name, following.start


def free_name(taken: Callable[[str], bool], start: datetime) -> str:
	"""« Breaking feed 2026-12-02T11:00:00 », en heure du poste ; numéroté, « … 2 », s'il est déjà pris."""
	base = NAME.format(start=grid.wall_hour(start).isoformat(timespec="seconds"))
	name = base
	number = 1
	while taken(name):
		number += 1
		name = f"{base} {number}"
	return name
