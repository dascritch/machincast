"""Ce qu'une rediffusion ne peut pas chevaucher (https://github.com/dascritch/machincast/issues/664) : sur les
HORIZON à venir, aucune de ses sessions ne recouvre celle d'un événement de même priorité ou plus haute, sa source et
les autres rediffusions comprises. La grille se lit comme Machin player la lit : une rediffusion ne joue qu'après une
session de sa source qui a eu lieu."""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta

from machincast.shared import grid
from machincast.shared.grid_postgres import current_grid
from machincast_rerun.queries import Connection

HORIZON = timedelta(weeks=12)
"""Jusqu'où une rediffusion qui revient est vérifiée : les douze semaines à venir."""
INSTANT = timedelta(minutes=1)
"""La place d'une session sans fin, pour la vérifier : sa première minute."""


@dataclass(frozen=True)
class Conflict:
	"""Une session de la rediffusion, et l'événement qu'elle chevauche."""

	rerun: int
	start: datetime
	other: str


def _sessions(event: grid.Event, start: datetime, end: datetime) -> list[tuple[datetime, datetime]]:
	"""Les sessions de l'événement, non sautées, en heure murale, qui touchent la période."""
	found = []
	for departure, arrival in grid.sessions(
		event, (start - timedelta(days=1)).date(), (end + timedelta(days=1)).date()
	):
		finish = (arrival) or (departure + INSTANT)
		if (departure.date() not in event.skipped_list) and (departure < end) and (finish > start):
			found.append((departure, finish))
	return found


def first_conflict(connection: Connection, reruns: Iterable[int], now: datetime) -> Conflict | None:
	"""Le premier chevauchement de l'une de ces rediffusions, déjà écrites dans la transaction ; None, aucun."""
	events = current_grid(connection).grid()
	start = grid.wall_hour(now)
	end = start + HORIZON
	for identifier in reruns:
		for rerun in events:
			if rerun.id == identifier:
				found = _conflict(rerun, events, start, end)
				if found is not None:
					return found
	return None


def _conflict(rerun: grid.Event, events: list[grid.Event], start: datetime, end: datetime) -> Conflict | None:
	rank = grid.RANKS[rerun.priority]
	for departure, arrival in _sessions(rerun, start, end):
		for other in events:
			if (other.id != rerun.id) and (grid.RANKS[other.priority] >= rank):
				for other_start, other_end in _sessions(other, departure, arrival):
					if (other_start < arrival) and (departure < other_end):
						return Conflict(rerun.id, departure, other.name)
	return None
