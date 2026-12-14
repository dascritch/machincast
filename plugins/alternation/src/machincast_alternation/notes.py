"""Ce que le plugin dit des événements dans l'onglet Événements de Machin interface, par le point
« interface.events_list » (https://github.com/dascritch/machincast/issues/661) :

- un créneau en alternance joue ses émissions à la place de sa liste : vide, elle n'est pas une anomalie ;
- une émission de l'alternance n'a pas de jour à elle : sa récurrence est celle que lui donne le créneau,
  « « Mercredi soir » : 1er et 3e mercredi du mois » ;
- un événement qui s'espace lui-même dit son rythme après ses jours, « mercredi, semaine paire ».

Pour la semaine type du calendrier (https://github.com/dascritch/machincast/issues/757), le rythme seul d'un événement
qui s'espace, « semaine paire » (EventNote.rhythm), et la règle d'une émission dans chaque créneau où elle joue,
« 1er et 3e mercredi du mois » (EventNote.slots).
"""

from machincast.interface.lists import EventNote
from machincast.shared import grid
from machincast.shared import week as first_day
from machincast_alternation import queries, rotation
from machincast_alternation.labels import frequency_label, rule
from machincast_alternation.queries import Connection
from machincast_alternation.texts import t


def _weekday(days: list[str]) -> int | None:
	"""Le jour de l'événement, s'il n'en a qu'un, pour nommer les rangs du mois."""
	if len(days) != 1:
		return None
	return grid.DAYS.index(days[0])


def _days(days: list[str]) -> str:
	"""Les jours, dans l'ordre de la semaine, du premier jour réglé (https://github.com/dascritch/machincast/issues/762)."""
	given = set()
	for day in days:
		given.add(grid.DAYS.index(day))
	found = []
	for index in first_day.ordered_days():
		if index in given:
			found.append(grid.DAY_NAMES[index])
	return ", ".join(found)


def _once_per_cycle(alternation: rotation.Alternation, show: int) -> int | None:
	"""Le nombre de semaines du cycle, quand l'émission n'y joue qu'une fois (https://github.com/dascritch/machincast/issues/856)."""
	period = rotation.PERIODS.get(alternation.mode)
	if len(rotation.ranks_of(alternation, show)) != 1:
		return None
	return period


def notes(connection: Connection) -> dict[int, EventNote]:
	"""Les notes du plugin, par identifiant d'événement."""
	found: dict[int, EventNote] = {}
	shared: dict[int, list[str]] = {}
	rules: dict[int, dict[int, str]] = {}
	cycles: dict[int, dict[int, int]] = {}
	with connection.transaction():
		lines = queries.alternations(connection)
	for identifier, name, days, properties in lines:
		frequency = rotation.read_frequency(properties)
		if (frequency is not None) and (days):
			rhythm = frequency_label(frequency, _weekday(days))
			recurrence = t("{days}, {week}").format(days=_days(days), week=rhythm)
			found[identifier] = EventNote(
				recurrence=recurrence, rhythm=rhythm, every_weeks=rotation.PERIODS.get(frequency.mode)
			)
		alternation = rotation.read(properties)
		if alternation is not None:
			found[identifier] = EventNote(replaces_items=True)
			for candidate in alternation.candidates:
				own_rule = rule(alternation, candidate, _weekday(days))
				text = t("“{slot}”: {rule}").format(slot=name, rule=own_rule)
				shared.setdefault(candidate, []).append(text)
				rules.setdefault(candidate, {})[identifier] = own_rule
				once = _once_per_cycle(alternation, candidate)
				if once is not None:
					cycles.setdefault(candidate, {})[identifier] = once
	for candidate, texts in shared.items():
		found[candidate] = EventNote(
			recurrence="; ".join(texts), slots=rules[candidate], slots_every_weeks=cycles.get(candidate, {})
		)
	return found
