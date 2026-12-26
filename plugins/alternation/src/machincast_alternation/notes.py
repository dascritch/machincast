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
from machincast_alternation import rotation
from machincast_alternation.alternations_repository import AlternationsRepository
from machincast_alternation.labels import frequency_label, rule
from machincast_alternation.texts import t


def _days(days: frozenset[int]) -> str:
	"""Les jours, dans l'ordre de la semaine, du premier jour réglé (https://github.com/dascritch/machincast/issues/762)."""
	return ", ".join([grid.DAY_NAMES[day] for day in first_day.ordered_days() if day in days])


HALF = 0.5
"""La part d'un créneau qu'une émission prend quand elle n'y passe qu'une fois toutes les 4 semaines : l'autre moitié
reste libre, pour montrer l'alternance (https://github.com/dascritch/machincast/issues/856)."""
NARROW_PERIOD = 4
"""Le cycle, en semaines, d'une émission qui ne prend que la moitié d'un créneau."""


def _share(period: int | None) -> float | None:
	"""La part du créneau d'une émission qui passe une fois par cycle de ce nombre de semaines ; None, toute."""
	if period == NARROW_PERIOD:
		return HALF
	return None


def _candidate_share(alternation: rotation.Alternation, show: int) -> float | None:
	"""La part du créneau d'une émission de l'alternance : celle d'un rang unique d'une rotation de 4 semaines."""
	if len(rotation.ranks_of(alternation, show)) != 1:
		return None
	return _share(rotation.PERIODS.get(alternation.mode))


def notes(repository: AlternationsRepository) -> dict[int, EventNote]:
	"""Les notes du plugin, par identifiant d'événement."""
	found: dict[int, EventNote] = {}
	shared: dict[int, list[str]] = {}
	rules: dict[int, dict[int, str]] = {}
	shares: dict[int, dict[int, float]] = {}
	for event in repository.alternations():
		weekday = rotation.only_day(event)
		frequency = rotation.read_frequency(event.properties)
		if (frequency is not None) and (event.days):
			rhythm = frequency_label(frequency, weekday)
			recurrence = t("{days}, {week}").format(days=_days(event.days), week=rhythm)
			found[event.id] = EventNote(
				recurrence=recurrence, rhythm=rhythm, share=_share(rotation.PERIODS.get(frequency.mode))
			)
		alternation = rotation.read(event.properties)
		if alternation is not None:
			found[event.id] = EventNote(replaces_items=True)
			for candidate in alternation.candidates:
				own_rule = rule(alternation, candidate, weekday)
				text = t("“{slot}”: {rule}").format(slot=event.name, rule=own_rule)
				shared.setdefault(candidate, []).append(text)
				rules.setdefault(candidate, {})[event.id] = own_rule
				share = _candidate_share(alternation, candidate)
				if share is not None:
					shares.setdefault(candidate, {})[event.id] = share
	for candidate, texts in shared.items():
		found[candidate] = EventNote(
			recurrence="; ".join(texts), slots=rules[candidate], slots_share=shares.get(candidate, {})
		)
	return found
