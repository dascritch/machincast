"""La semaine type du calendrier (https://github.com/dascritch/machincast/issues/757, ticket enfant de
https://github.com/dascritch/machincast/issues/731).

Une vue de la semaine qui dessine toute la grille, et non une semaine datée : chaque événement récurrent non supprimé,
à ses jours et à ses heures, même quand il ne passe pas cette semaine-là. Chaque bloc dit sa récurrence :
« Chaque semaine », ou le rythme qu'un plugin lui donne (machincast.interface.lists.EventNote.rhythm, « semaine
paire »). Un créneau dont un plugin fait jouer d'autres émissions, un créneau en alternance, laisse sa place à ces
émissions, côte à côte, chacune avec sa règle dans le créneau (EventNote.slots, « 1er et 3e mardi du mois ») ; une
émission qui ne joue que par un créneau n'a pas d'autre bloc.

Elle ne montre ni ce qui a été diffusé, ni les sessions sautées, ni les événements ponctuels, ni le fil musical
permanent. Les blocs se dessinent sur les jours de la semaine montrée, du premier jour de la semaine au dernier, à
l'heure où commence un jour (machincast.shared.week) ; une occurrence sans fin va jusqu'à la fin de son jour.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from machincast.i18n import _
from machincast.interface.lists import EventNote
from machincast.shared import week
from machincast.shared.grid import Event, Occurrence, Planned, wall_hour

EVERY_WEEK = _("Every week")
"""La récurrence d'un événement qui revient chaque semaine."""
ONE_DAY = timedelta(days=1)


@dataclass(frozen=True)
class Entry:
	"""Un événement de la semaine type : ce qui le dessine, à ses jours et à ses heures, et sa récurrence."""

	shown: Event
	"""L'événement du bloc : celui du créneau, ou une émission qui y joue."""
	slot: Event
	"""L'événement qui donne les jours et les heures."""
	rhythm: str
	every_weeks: int | None = None
	"""Le nombre de semaines entre deux de ses passages, quand il ne passe qu'une fois par cycle
	(https://github.com/dascritch/machincast/issues/856)."""


def entries(events: list[Event], slots: Mapping[int, tuple[int, ...]], notes: Mapping[int, EventNote]) -> list[Entry]:
	"""Les événements de la semaine type : les récurrents, ou les émissions qui jouent dans leur créneau."""
	by_id: dict[int, Event] = {}
	played: set[int] = set()
	for event in events:
		by_id[event.id] = event
	for candidates in slots.values():
		played.update(candidates)
	found = []
	for event in events:
		recurring = (event.days != frozenset()) and (event.start is not None) and (event.deleted_at is None)
		if (recurring) and (event.id not in played):
			found.extend(_entries(event, slots.get(event.id, ()), by_id, notes))
	return found


def _entries(
	slot: Event, candidates: tuple[int, ...], by_id: Mapping[int, Event], notes: Mapping[int, EventNote]
) -> list[Entry]:
	"""Le créneau lui-même, ou les émissions qu'il fait jouer, chacune avec sa règle."""
	if candidates == ():
		note = notes.get(slot.id, EventNote())
		return [Entry(slot, slot, (note.rhythm) or (EVERY_WEEK), note.every_weeks)]
	found = []
	for identifier in candidates:
		shown = by_id.get(identifier)
		if shown is not None:
			note = notes.get(identifier, EventNote())
			found.append(Entry(shown, slot, note.slots.get(slot.id, ""), note.slots_every_weeks.get(slot.id)))
	return found


def planned(entry: Entry, days: list[date]) -> list[Planned]:
	"""Les occurrences de l'entrée sur les jours montrés, et la veille du premier et le lendemain du dernier : une
	occurrence qui passe le début d'un jour déborde sur le suivant, ou sur le précédent."""
	slot = entry.slot
	assert slot.start is not None
	start = wall_hour(slot.start)
	length = None
	if slot.end is not None:
		length = wall_hour(slot.end) - start
	found = []
	day = days[0] - ONE_DAY
	while day <= days[-1] + ONE_DAY:
		if day.weekday() in slot.days:
			begins = datetime.combine(day, start.time())
			ends = week.opening(week.grid_day(begins) + ONE_DAY)
			if length is not None:
				ends = begins + length
			occurrence = Occurrence(entry.shown, begins, ends)
			found.append(Planned(occurrence, begins, ends, ((begins, ends),)))
		day += ONE_DAY
	return found
