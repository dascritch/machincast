"""L'alternance d'un événement « méta » (https://github.com/dascritch/machincast/issues/609) : les émissions qui se
partagent son créneau, laquelle joue selon la semaine du mois, ou une semaine sur deux, et les choix faits à la main
pour une date.

Elle est rangée dans la colonne properties de l'événement (https://github.com/dascritch/machincast/issues/607), sous
la clé du plugin :

	{"alternation": {"mode": "monthly", "candidates": [12, 13, 14],
	"rotation": {"1": 12, "2": 13, "3": 14, "4": 13, "5": null}, "choices": {"2026-12-16": 12}}}

- mode : « monthly », par mois, la rotation va de 1 à 5, la n-ième occurrence du jour dans le mois (week) ;
  « fortnightly », par quinzaine, de 1 à 2, une semaine sur deux, « three_weekly », de 1 à 3, une semaine sur
  trois, « four_weekly », de 1 à 4, une semaine sur quatre, comptées depuis la semaine de la première occurrence de
  l'événement (cycle) ; monthly sans lui ;
- candidates : les événements qu'il fait jouer, hors grille (machincast.shared.grid.Substitution) ;
- rotation : pour chaque rang, celui qui joue ; null, l'événement joue lui-même ;
- choices : pour une date, celui qui joue, à la place de la rotation.

Un identifiant qui n'est pas parmi les candidats est ignoré.

Un événement qui revient peut aussi s'espacer lui-même (https://github.com/dascritch/machincast/issues/661), sans
autre émission : il ne joue que certaines semaines, et son créneau revient les autres à ce qui est en dessous, le plus
souvent le fil musical. Sous la même clé :

	{"alternation": {"frequency": "fortnightly", "week": 2}}

- frequency : « fortnightly », une semaine sur deux, « three_weekly », sur trois, « four_weekly », sur quatre, selon
  le numéro ISO de la semaine (iso_rank) : en quinzaine, week 1 pour les semaines impaires, 2 pour les paires ; ou
  « monthly », la week-ième occurrence de son jour dans le mois (week). Après une année de 53 semaines, comme 2026,
  la semaine 53 et la semaine 1 sont deux semaines impaires de suite ;
- week : la semaine où il joue.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date

from machincast.shared.grid import Event, Substitution, wall_hour

KEY = "alternation"
"""La clé du plugin dans properties."""
MONTHLY = "monthly"
FORTNIGHTLY = "fortnightly"
THREE_WEEKLY = "three_weekly"
FOUR_WEEKLY = "four_weekly"
MODES = (MONTHLY, FORTNIGHTLY, THREE_WEEKLY, FOUR_WEEKLY)
WEEKS = (1, 2, 3, 4, 5)
"""Les rangs d'un jour dans le mois : un mois en a quatre ou cinq."""
PERIODS = {FORTNIGHTLY: 2, THREE_WEEKLY: 3, FOUR_WEEKLY: 4}
"""Les rythmes d'une semaine sur deux, trois ou quatre : le nombre de semaines de leur cycle
(https://github.com/dascritch/machincast/issues/609)."""
RANKS = {MONTHLY: WEEKS, FORTNIGHTLY: (1, 2), THREE_WEEKLY: (1, 2, 3), FOUR_WEEKLY: (1, 2, 3, 4)}
"""Les rangs de la rotation, selon le rythme."""


FREQUENCIES = (FORTNIGHTLY, THREE_WEEKLY, FOUR_WEEKLY, MONTHLY)
"""Les rythmes d'un événement qui s'espace lui-même (https://github.com/dascritch/machincast/issues/661)."""


@dataclass(frozen=True)
class Frequency:
	"""Un événement qui ne joue que certaines semaines."""

	mode: str
	week: int

	def occurs(self, day: date) -> bool:
		"""Joue-t-il ce jour ?"""
		return rank_of(self.mode, day) == self.week

	def stored(self) -> dict[str, object]:
		return {"frequency": self.mode, "week": self.week}


def rank_of(mode: str, day: date) -> int:
	"""Le rang de ce jour selon le rythme : sa semaine du mois, ou celle de son numéro ISO, une sur deux, trois ou
	quatre."""
	if mode in PERIODS:
		return iso_rank(day, PERIODS[mode])
	return week(day)


def iso_rank(day: date, period: int) -> int:
	"""1 à period selon le numéro ISO de la semaine : en quinzaine, 1 pour une semaine impaire, 2 pour une paire."""
	return ((day.isocalendar().week - 1) % period) + 1


def ranks_of(alternation: "Alternation", show: int) -> list[int]:
	"""Les rangs de la rotation où joue cette émission."""
	found = []
	for rank in RANKS[alternation.mode]:
		if alternation.rotation.get(rank) == show:
			found.append(rank)
	return found


def read_frequency(properties: Mapping[str, object]) -> Frequency | None:
	"""Le rythme d'un événement qui s'espace lui-même ; None sans lui."""
	found = properties.get(KEY)
	if (not isinstance(found, Mapping)) or (found.get("frequency") not in FREQUENCIES):
		return None
	mode = str(found.get("frequency"))
	chosen = _identifier(found.get("week"))
	if chosen not in RANKS[mode]:
		chosen = 1
	return Frequency(mode, int(str(chosen)))


@dataclass(frozen=True)
class Alternation:
	candidates: tuple[int, ...] = ()
	rotation: Mapping[int, int | None] = field(default_factory=dict)
	choices: Mapping[date, int] = field(default_factory=dict)
	mode: str = MONTHLY

	def rank(self, day: date, first: date | None) -> int:
		"""Le rang de ce jour dans la rotation : sa semaine du mois, ou du cycle de deux, trois ou quatre semaines qui
		part de first, la première occurrence de l'événement ; sans elle, par mois."""
		if (self.mode in PERIODS) and (first is not None):
			return cycle(day, first, PERIODS[self.mode])
		return week(day)

	def playing(self, day: date, first: date | None = None) -> int | None:
		"""L'événement qui joue l'occurrence qui commence ce jour : le choix fait pour la date, sinon la rotation."""
		chosen = self.choices.get(day)
		if chosen not in self.candidates:
			chosen = self.rotation.get(self.rank(day, first))
		if chosen not in self.candidates:
			return None
		return chosen

	def stored(self) -> dict[str, object]:
		"""Ce qui se range sous la clé du plugin : la rotation, seulement pour les rangs de son rythme."""
		rotation: dict[str, int | None] = {}
		for rank in RANKS[self.mode]:
			rotation[str(rank)] = self.rotation.get(rank)
		choices: dict[str, int] = {}
		for day, chosen in sorted(self.choices.items()):
			choices[day.isoformat()] = chosen
		return {"mode": self.mode, "candidates": sorted(self.candidates), "rotation": rotation, "choices": choices}


def week(day: date) -> int:
	"""Le rang de ce jour parmi les mêmes jours de son mois : 1 du 1er au 7, 2 du 8 au 14, et ainsi de suite."""
	return ((day.day - 1) // 7) + 1


def cycle(day: date, first: date, period: int) -> int:
	"""Le rang de ce jour dans son cycle de period semaines : 1 la semaine de first, 2 la suivante… puis 1 de nouveau,
	d'un mois à l'autre ; les semaines vont de first à six jours après."""
	return (((day - first).days // 7) % period) + 1


def fortnight(day: date, first: date) -> int:
	"""Le rang de ce jour dans sa quinzaine : 1 la semaine de first, 2 la suivante, puis 1 de nouveau."""
	return cycle(day, first, 2)


def first_day(event: Event) -> date | None:
	"""Le jour de la première occurrence de l'événement, en heure murale ; None sans début."""
	if event.start is None:
		return None
	return wall_hour(event.start).date()


def only_day(event: Event) -> int | None:
	"""Le jour de la semaine de l'événement, s'il n'en a qu'un, pour nommer les rangs du mois."""
	if len(event.days) == 1:
		(day,) = tuple(event.days)
		return day
	return None


def _identifier(value: object) -> int | None:
	if (isinstance(value, int)) and (not isinstance(value, bool)):
		return value
	return None


def read(properties: Mapping[str, object]) -> Alternation | None:
	"""L'alternance rangée dans ces propriétés ; None sans elle, ou pour un événement qui s'espace lui-même. Ce qui ne
	se lit pas est laissé."""
	found = properties.get(KEY)
	if (not isinstance(found, Mapping)) or ("frequency" in found):
		return None
	candidates = []
	given = found.get("candidates")
	if isinstance(given, (list, tuple)):
		for value in given:
			identifier = _identifier(value)
			if (identifier is not None) and (identifier not in candidates):
				candidates.append(identifier)
	rotation: dict[int, int | None] = {}
	given_rotation = found.get("rotation")
	if isinstance(given_rotation, Mapping):
		for rank in WEEKS:
			rotation[rank] = _identifier(given_rotation.get(str(rank)))
	choices: dict[date, int] = {}
	given_choices = found.get("choices")
	if isinstance(given_choices, Mapping):
		for text, value in given_choices.items():
			identifier = _identifier(value)
			day = _day(str(text))
			if (identifier is not None) and (day is not None):
				choices[day] = identifier
	mode = MONTHLY
	if found.get("mode") in MODES:
		mode = str(found.get("mode"))
	return Alternation(tuple(candidates), rotation, choices, mode)


def stored_in(event: Event | None) -> Alternation | None:
	"""L'alternance de cet événement ; None sans elle, ou sans événement."""
	if event is None:
		return None
	return read(event.properties)


def _day(text: str) -> date | None:
	try:
		return date.fromisoformat(text)
	except ValueError:
		return None


def _hidden(event: Event) -> frozenset[int]:
	found = read(event.properties)
	if found is None:
		return frozenset()
	return frozenset(found.candidates)


def _playing(event: Event, day: date) -> int | None:
	found = read(event.properties)
	if found is None:
		return None
	return found.playing(day, first_day(event))


def _occurs(event: Event, day: date) -> bool | None:
	found = read_frequency(event.properties)
	if found is None:
		return None
	return found.occurs(day)


def substitution() -> Substitution:
	"""Ce que le plugin répond au point « grid.substitutions » : ses candidats hors grille, celui qui joue chaque
	occurrence, et les jours où joue un événement qui s'espace lui-même."""
	return Substitution(_hidden, _playing, _occurs)
