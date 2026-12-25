"""Grille des événements et choix de l'événement actif (https://github.com/dascritch/machincast/issues/12, spec § 4.1).

À tout instant, l'événement actif est celui de plus haute priorité (spécial > émission > fil musical) dont une
occurrence couvre l'instant, sauf si cette occurrence s'est terminée plus tôt (liste épuisée d'un événement sans
fin). À priorité égale, une occurrence sans fin, ou un fil musical permanent, laisse la place à toute occurrence qui
a commencé après elle, et reprend après (https://github.com/dascritch/machincast/issues/32) : un fil permanent sert
de fond. Sinon, deux événements de même priorité qui se chevauchent sont départagés par leur date de modification :
le dernier modifié en base l'emporte. L'interface refuse ces chevauchements à la saisie (chevauchement).

Dates d'un événement (spec § 3.1) : debut et fin sont ceux de sa première occurrence.

- Un fil musical sans debut ni fin est permanent.
- Sans jours de récurrence, l'événement a une seule occurrence, [debut, fin[, ou [debut, ∞[ sans fin.
- Avec des jours de récurrence, il revient chacun de ces jours à partir de sa première occurrence, à la même
  heure que debut, et dure jusqu'à l'heure de fin, autant de jours plus tard que la première occurrence : un
  événement peut passer minuit, et c'est le jour de son début qui compte.
- Sans fin, une occurrence couvre l'instant à partir de son début, jusqu'à ce que sa liste soit épuisée : le
  binaire la déclare alors terminée (Occurrence.cle).

Une session sautée (https://github.com/dascritch/machincast/issues/273), désignée par le jour où elle commence
(Evenement.sautees), n'existe pas pour la grille : elle ne joue pas, ne coupe rien, ne chevauche rien. Seul le
calendrier la montre (prevoir, Prevue.sautee).

Un événement de secours (https://github.com/dascritch/machincast/issues/16) n'est jamais actif par la grille :
sans date ni jour, sa liste ne joue qu'à la place d'un stream tombé (machincast.player.rundown).

Le poste travaille en heure locale, celle de Paris : la grille calcule en heure murale, sans fuseau à manier.
Au changement d'heure, un événement garde donc son heure (spec § 4.1 : aucune règle particulière).
"""

import logging
from collections.abc import Callable, Iterable, Mapping, Sequence, Set
from dataclasses import dataclass, field, replace
from datetime import UTC, date, datetime, timedelta
from enum import StrEnum

import psycopg
from psycopg.rows import TupleRow

from machincast import plugins
from machincast.conversion import integer_or_none
from machincast.i18n import _, current
from machincast.shared import queries

log = logging.getLogger(__name__)


class Priority(StrEnum):
	"""Valeurs du type event_priority, de la plus basse à la plus haute."""

	FALLBACK = "fallback"
	"""Hors grille : remplace un stream tombé, jamais actif à une heure donnée."""
	BACKGROUND_PROGRAMMING = "background_programming"
	SHOW = "show"
	SPECIAL = "special"
	BREAKING = "breaking"
	"""Imprévu : une situation qu'on ne programme pas, comme une alerte de la sécurité civile, au-dessus de tout
	(https://github.com/dascritch/machincast/issues/402). Une seule occurrence, jamais de récurrence."""


def ranks[T](ordered: Iterable[T]) -> dict[T, int]:
	"""Le rang de chaque élément, dans l'ordre donné."""
	found = {}
	for rank, element in enumerate(ordered):
		found[element] = rank
	return found


RANKS = ranks(Priority)

NEVER = datetime.min.replace(tzinfo=UTC)
"""Date de modification d'un événement qui n'en a pas."""
DAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
"""Valeurs du type weekday, dans l'ordre de datetime.weekday()."""
DAY_NAMES = (_("Monday"), _("Tuesday"), _("Wednesday"), _("Thursday"), _("Friday"), _("Saturday"), _("Sunday"))
"""Leurs noms à l'écran, dans le même ordre : ceux aussi des cases de la fiche d'un événement."""


def day_in_text(day: int) -> str:
	"""Le nom d'un jour dans une phrase : « mercredi » en français, « Wednesday » en anglais, qui garde sa majuscule
	(https://github.com/dascritch/machincast/issues/1022)."""
	if current() == "fr":
		return DAY_NAMES[day].lower()
	return DAY_NAMES[day]


@dataclass(frozen=True)
class Event:
	id: int
	name: str
	priority: Priority
	start: datetime | None
	"""Début de la première occurrence ; None pour un fil musical permanent."""
	end: datetime | None
	days: frozenset[int]
	"""Jours de récurrence, 0 pour lundi ; vide si l'événement n'a qu'une occurrence."""
	modified_at: datetime
	skipped_list: frozenset[date] = frozenset()
	"""Les jours où commencent ses sessions sautées (https://github.com/dascritch/machincast/issues/273)."""
	deleted_at: datetime | None = None
	"""Supprimé depuis l'interface (https://github.com/dascritch/machincast/issues/267) : il ne joue plus après ;
	seul le calendrier lit un événement supprimé, pour ses occurrences d'avant
	(https://github.com/dascritch/machincast/issues/269)."""
	end_of_list: str = "replay"
	"""Que faire à la fin de sa liste, avant la fin de son occurrence
	(https://github.com/dascritch/machincast/issues/350) : « replay », la rejouer ; « background_programming »,
	laisser l'antenne à l'événement en dessous, le fil musical ; « fallback », passer au secours de fin de liste.
	Sans fin d'occurrence, la liste ne boucle pas."""
	end_fallback: int | None = None
	"""Le secours de fin de liste, pour « fallback »."""
	stream_fallback: int | None = None
	"""Le secours d'un stream de sa liste qui tombe ; il l'emporte sur celui du stream."""
	properties: Mapping[str, object] = field(default_factory=dict, compare=False, hash=False)
	"""Sa colonne properties (https://github.com/dascritch/machincast/issues/607), celles des plugins comprises."""
	played_by: Callable[[date], "Event | None"] | None = field(default=None, compare=False, hash=False, repr=False)
	"""L'événement qui joue son occurrence qui commence ce jour, choisi par un plugin ; None, ou sans lui, elle se joue
	elle-même (https://github.com/dascritch/machincast/issues/608)."""
	occurs: Callable[[date], bool] | None = field(default=None, compare=False, hash=False, repr=False)
	"""Pour un événement qui revient : joue-t-il ce jour, l'un de ses jours de la semaine ? Un plugin l'espace, une
	semaine sur deux, sur trois, sur quatre ou une fois par mois (https://github.com/dascritch/machincast/issues/661) ;
	None, ou sans lui, il joue chacun de ses jours."""
	released: datetime | None = None
	"""Pour l'émission d'un créneau en alternance supprimé : la suppression du créneau, en heure murale. Elle ne joue que
	ses occurrences qui commencent après : avant, le créneau la faisait jouer
	(https://github.com/dascritch/machincast/issues/705)."""
	replaying: "Replay | None" = field(default=None, compare=False, hash=False)
	"""Pour l'événement qui joue l'occurrence d'un autre en rejouant l'une de ses sessions
	(https://github.com/dascritch/machincast/issues/691) : cette session, celle de l'événement qui l'a effectivement
	jouée."""


@dataclass(frozen=True)
class Replay:
	"""La session passée qu'une occurrence rejoue (https://github.com/dascritch/machincast/issues/691) : l'événement, et
	le jour où commence sa session ; sounds, elle en rejoue les mêmes sonores, dans le même ordre, plutôt que la liste
	(https://github.com/dascritch/machincast/issues/692). La grille y ajoute le début et la fin de la session, en heure
	murale, None sans début connu."""

	event: int
	day: date
	sounds: bool = False
	start: datetime | None = None
	end: datetime | None = None


@dataclass(frozen=True)
class Substitution:
	"""Ce qu'un plugin abonné au point « grid.substitutions » répond (https://github.com/dascritch/machincast/issues/608)."""

	hidden: Callable[[Event], Set[int]]
	"""Les événements que cet événement fait jouer : hors grille, ils ne jouent que par lui."""
	playing: Callable[[Event, date], int | None]
	"""L'événement qui joue l'occurrence de cet événement qui commence ce jour ; None, il la joue lui-même."""
	occurs: Callable[[Event, date], bool | None] | None = None
	"""Un événement qui revient joue-t-il ce jour, l'un de ses jours de la semaine
	(https://github.com/dascritch/machincast/issues/661) ? None : le plugin ne l'espace pas."""
	replaying: Callable[[Event, date], Replay | None] | None = None
	"""La session passée d'un autre événement que rejoue l'occurrence de cet événement qui commence ce jour
	(https://github.com/dascritch/machincast/issues/691) ; None, elle n'en rejoue pas."""


SUBSTITUTIONS = "grid.substitutions"
"""Le point d'extension des substitutions (machincast.plugins.points.CORE)."""


@dataclass(frozen=True)
class Occurrence:
	event: Event
	start: datetime | None
	"""Début de l'occurrence, en heure murale du poste ; None pour un fil musical permanent."""
	end: datetime | None
	"""None pour une occurrence sans fin, qui dure jusqu'à l'épuisement de sa liste."""
	started: datetime | None = field(default=None, compare=False)
	"""Pour une occurrence avancée (https://github.com/dascritch/machincast/issues/257) : l'heure murale où elle a
	commencé, avant son début prévu. Sa liste se compte depuis là. Elle ne change ni la clé, ni l'égalité."""
	restarted: datetime | None = field(default=None, compare=False)
	"""Pour une occurrence recommencée à la main (https://github.com/dascritch/machincast/issues/366) : l'instant où
	sa liste est repartie de son premier élément ; elle se compte depuis là, même pour un fil musical."""

	@property
	def key(self) -> tuple[int, datetime | None]:
		"""Identifie l'occurrence, pour la déclarer terminée plus tôt."""
		return self.event.id, self.start


def wall_hour(moment: datetime) -> datetime:
	"""Heure du poste, sans fuseau : la machine travaille en heure locale, celle de Paris."""
	if moment.tzinfo is None:
		return moment
	return moment.astimezone().replace(tzinfo=None)


def _wall_hour_or_none(moment: datetime | None) -> datetime | None:
	if moment is None:
		return None
	return wall_hour(moment)


def _played(event: Event, start: datetime) -> Event:
	"""L'événement qui joue l'occurrence qui commence à start : celui que choisit un plugin, sur le créneau, avec la
	priorité, les sessions sautées et la suppression de l'événement qui le fait jouer ; sa clé est la sienne
	(https://github.com/dascritch/machincast/issues/608). Sans choix, l'événement lui-même."""
	if event.played_by is None:
		return event
	chosen = event.played_by(start.date())
	if chosen is None:
		return event
	return replace(
		chosen,
		priority=event.priority,
		start=event.start,
		end=event.end,
		days=event.days,
		modified_at=event.modified_at,
		skipped_list=event.skipped_list,
		deleted_at=event.deleted_at,
		played_by=None,
	)


def _covers(start: datetime, end: datetime | None, moment: datetime) -> bool:
	return (start <= moment) and ((end is None) or (moment < end))


def occurrence(event: Event, instant: datetime) -> Occurrence | None:
	"""Occurrence de l'événement qui couvre l'instant, ou None. Ses dates sont en heure murale du poste."""
	if event.start is None:
		return Occurrence(event, None, None)
	start = wall_hour(event.start)
	end = _wall_hour_or_none(event.end)
	moment = wall_hour(instant)
	if not event.days:
		if (not _covers(start, end, moment)) or (start.date() in event.skipped_list):
			return None
		return Occurrence(_played(event, start), start, end)

	first_day = start.date()
	duration_in_days: int | None = None
	if end is not None:
		duration_in_days = (end.date() - first_day).days
	# Une occurrence avec fin a commencé au plus tôt autant de jours avant que dure la première ; une occurrence
	# sans fin, dans la semaine qui précède.
	if duration_in_days is None:
		recoil = 7
	else:
		recoil = duration_in_days
	for gap in range(recoil + 1):
		day = moment.date() - timedelta(days=gap)
		if _starts_on(event, day, first_day):
			departure = datetime.combine(day, start.time())
			arrival = None
			if (end is not None) and (duration_in_days is not None):
				arrival = datetime.combine(day + timedelta(days=duration_in_days), end.time())
			if _covers(departure, arrival, moment):
				return Occurrence(_played(event, departure), departure, arrival)
	return None


def _starts_on(event: Event, day: date, first_day: date) -> bool:
	"""Une occurrence de l'événement peut commencer ce jour : le premier, ou un jour de sa semaine après lui, s'il n'est
	pas sauté."""
	if not on_day(event, day, first_day):
		return False
	if (event.start is not None) and (not _released_on(event, datetime.combine(day, wall_hour(event.start).time()))):
		return False
	return day not in event.skipped_list


def _released_on(event: Event, start: datetime) -> bool:
	"""L'occurrence qui commence à cet instant, en heure murale, joue-t-elle encore, celle d'une émission d'un créneau
	en alternance supprimé (Event.released) ?"""
	return (event.released is None) or (start >= event.released)


def on_day(event: Event, day: date, first_day: date) -> bool:
	"""Une occurrence de l'événement commence ce jour, sautée ou non : le premier, ou un jour de sa semaine après lui,
	que le plugin qui l'espace lui laisse (Event.occurs, https://github.com/dascritch/machincast/issues/661)."""
	if (day < first_day) or ((day != first_day) and (day.weekday() not in event.days)):
		return False
	return (not event.days) or (event.occurs is None) or (event.occurs(day))


def active_event(
	events: Iterable[Event],
	instant: datetime,
	finished_list: Set[tuple[int, datetime | None]] = frozenset(),
	advanced: Occurrence | None = None,
) -> Occurrence | None:
	"""Occurrence de l'événement actif à l'instant, ou None si aucun ne le couvre.

	terminees contient les clés (Occurrence.cle) des occurrences terminées plus tôt, liste épuisée. Une occurrence
	avancée (https://github.com/dascritch/machincast/issues/257), tant qu'elle n'est pas terminée, est active avant son
	début prévu, au-dessus de tout ; à son début, la grille la retrouve, avec la même clé.
	"""
	if (
		(advanced is not None)
		and (advanced.start is not None)
		and (advanced.key not in finished_list)
		and (wall_hour(instant) < advanced.start)
	):
		return advanced
	candidates = []
	for e in events:
		if (
			(e.priority is not Priority.FALLBACK)
			and ((o := occurrence(e, instant)) is not None)
			and (o.key not in finished_list)
		):
			candidates.append(o)
	return _winning(candidates)


def _yields(opened: Occurrence, others: Iterable[Occurrence]) -> bool:
	"""Une occurrence sans fin, ou permanente, laisse la place à une occurrence qui a commencé après elle."""
	if opened.end is not None:
		return False
	return any(
		(other.start is not None) and ((opened.start is None) or (other.start > opened.start)) for other in others
	)


def sessions(event: Event, de: date, a: date) -> list[tuple[datetime, datetime | None]]:
	"""Début et fin, en heure murale, des sessions d'un événement qui commencent du premier jour, inclus, au second,
	exclu, sautées comprises : celles que l'interface peut sauter ou rétablir
	(https://github.com/dascritch/machincast/issues/273)."""
	return _occurrences(event, de, a, with_skipped=True)


def _occurrences(
	event: Event, de: date, a: date, *, with_skipped: bool = False
) -> list[tuple[datetime, datetime | None]]:
	"""Début et fin, en heure murale, des occurrences qui commencent du premier jour, inclus, au second, exclu ; sans
	les sessions sautées, sauf demande. Rien pour un événement sans début."""
	if event.start is None:
		return []
	start = wall_hour(event.start)
	end = _wall_hour_or_none(event.end)
	duration_in_days: int | None = None
	if end is not None:
		duration_in_days = (end.date() - start.date()).days
	found_list: list[tuple[datetime, datetime | None]] = []

	def add_day_occurrence(gap: int) -> None:
		day = de + timedelta(days=gap)
		if not on_day(event, day, start.date()):
			return
		if (day in event.skipped_list) and (not with_skipped):
			return
		if not _released_on(event, datetime.combine(day, start.time())):
			return
		arrival = None
		if (end is not None) and (duration_in_days is not None):
			arrival = datetime.combine(day + timedelta(days=duration_in_days), end.time())
		found_list.append((datetime.combine(day, start.time()), arrival))

	for gap in range((a - de).days):
		add_day_occurrence(gap)
	return found_list


def _common_instant(
	first: tuple[datetime, datetime | None], second: tuple[datetime, datetime | None]
) -> datetime | None:
	"""Le premier instant commun à deux occurrences ; une occurrence sans fin ne compte que par son début."""
	(start, end), (other_start, other_end) = first, second
	if (end is None) and (other_end is None):
		if start == other_start:
			return start
		return None
	if end is None:
		if _covers(other_start, other_end, start):
			return start
		return None
	if other_end is None:
		if _covers(start, end, other_start):
			return other_start
		return None
	if (start < other_end) and (other_start < end):
		return max(start, other_start)
	return None


def _to_leave_of(
	occurrences: list[tuple[datetime, datetime | None]], since: datetime | None
) -> list[tuple[datetime, datetime | None]]:
	"""Les occurrences ramenées à ce qui en reste à partir de l'instant, en heure murale : une occurrence finie avant
	disparaît, une occurrence en cours commence à l'instant, une occurrence sans fin commencée avant disparaît."""
	if since is None:
		return occurrences
	remaining_list: list[tuple[datetime, datetime | None]] = []
	for start, end in occurrences:
		if end is None:
			if start >= since:
				remaining_list.append((max(start, since), end))
		else:
			if end > since:
				remaining_list.append((max(start, since), end))
	return remaining_list


def overlap(event: Event, others: Iterable[Event], since: datetime | None = None) -> tuple[Event, datetime] | None:
	"""Le premier événement de même priorité que l'événement chevauche, avec le premier instant commun, en heure
	murale ; None s'il n'en chevauche aucun (spec § 4.1, https://github.com/dascritch/machincast/issues/32).

	Un événement sans début ne chevauche rien : un fil musical permanent sert de fond, un événement de secours est
	hors grille. Une occurrence sans fin ne compte que par son début. Les occurrences se répètent chaque semaine : il
	suffit de les comparer de part et d'autre du début le plus tardif des deux, sur une semaine et leurs durées ; sur
	un an quand un plugin peut espacer l'un des deux (Event.occurs), une semaine sur deux, sur trois, sur quatre ou une
	fois par mois (https://github.com/dascritch/machincast/issues/712).

	Avec un instant, seul compte ce qui chevauche à partir de lui : la grille déjà diffusée ne bloque rien, un
	chevauchement en cours compte à partir de l'instant (https://github.com/dascritch/machincast/issues/271).
	"""
	wall = _wall_hour_or_none(since)
	found_list: list[tuple[datetime, int, Event]] = []
	if event.start is None:
		return None

	def find_overlap(other: Event, event_start: datetime) -> None:
		"""Le premier instant commun de l'événement et d'un autre de même priorité, noté dans found_list."""
		if (other.priority is not event.priority) or (other.start is None):
			return
		duration = _covered_days(event) + _covered_days(other)
		pivot = max(wall_hour(event_start), wall_hour(other.start), (wall) or (datetime.min)).date()
		span = 8
		if (event.occurs is not None) or (other.occurs is not None):
			span = SPACED_OVERLAP_DAYS
		de, a = pivot - timedelta(days=duration + 1), pivot + timedelta(days=duration + span)
		first_list = _to_leave_of(_occurrences(event, de, a), wall)
		second_list = _to_leave_of(_occurrences(other, de, a), wall)
		instant = _first_common_instant(first_list, second_list)
		if instant is not None:
			found_list.append((instant, other.id, other))

	for other in others:
		find_overlap(other, event.start)
	if not found_list:
		return None
	instant, _identifier, other = min(found_list, key=lambda found: (found[0], found[1]))
	return other, instant


SPACED_OVERLAP_DAYS = 372
"""Sur combien de jours se comparent les occurrences d'événements qu'un plugin peut espacer : un an, et une semaine
(https://github.com/dascritch/machincast/issues/712)."""


def _first_common_instant(
	first_list: list[tuple[datetime, datetime | None]], second_list: list[tuple[datetime, datetime | None]]
) -> datetime | None:
	"""Le premier instant commun à deux listes d'occurrences, chacune par début croissant : elles s'avancent ensemble,
	celle dont l'occurrence finit la première d'abord, plutôt que de comparer chaque paire."""
	first_index = 0
	second_index = 0
	found: datetime | None = None
	while (first_index < len(first_list)) and (second_index < len(second_list)):
		first = first_list[first_index]
		second = second_list[second_index]
		instant = _common_instant(first, second)
		if (instant is not None) and ((found is None) or (instant < found)):
			found = instant
		if _finish(first) <= _finish(second):
			first_index += 1
		else:
			second_index += 1
	return found


def _finish(occurrence: tuple[datetime, datetime | None]) -> datetime:
	"""La fin d'une occurrence ; son début, sans fin."""
	start, end = occurrence
	if end is None:
		return start
	return end


def _covered_days(event: Event) -> int:
	"""Jours que touche une occurrence, au-delà de celui de son début ; aucun pour une occurrence sans fin."""
	if (event.start is None) or (event.end is None):
		return 0
	return (wall_hour(event.end).date() - wall_hour(event.start).date()).days


def _single_bounds(event: Event, start: datetime, end: datetime | None) -> list[datetime]:
	"""Début et fin d'un événement sans jours de répétition, sauf si sa session est sautée."""
	bounds: list[datetime] = []
	if start.date() in event.skipped_list:
		return bounds
	bounds.append(start)
	if end is not None:
		bounds.append(end)
	return bounds


def _day_bounds(
	event: Event, day: date, start: datetime, end: datetime | None, duration_in_days: int | None
) -> list[datetime]:
	"""Début et fin de l'occurrence d'un événement répété qui commence ce jour-là ; aucun si le jour n'est pas le sien
	ou si sa session est sautée."""
	bounds: list[datetime] = []
	if not on_day(event, day, start.date()):
		return bounds
	if day in event.skipped_list:
		return bounds
	bounds.append(datetime.combine(day, start.time()))
	if (end is not None) and (duration_in_days is not None):
		bounds.append(datetime.combine(day + timedelta(days=duration_in_days), end.time()))
	return bounds


def _weekly_bounds(event: Event, moment: datetime, start: datetime, end: datetime | None) -> list[datetime]:
	"""Débuts et fins d'un événement répété, autour de l'instant : les occurrences commencées dans la semaine passée
	peuvent encore finir, celles de la semaine à venir, commencer."""
	duration_in_days: int | None = None
	if end is not None:
		duration_in_days = (end.date() - start.date()).days
	bounds: list[datetime] = []
	for gap in range(-8 - ((duration_in_days) or (0)), 8):
		day = moment.date() + timedelta(days=gap)
		bounds += _day_bounds(event, day, start, end, duration_in_days)
	return bounds


def _event_bounds(event: Event, moment: datetime) -> list[datetime]:
	"""Débuts et fins de l'événement qui comptent pour la grille, autour de l'instant."""
	if (event.priority is Priority.FALLBACK) or (event.start is None):
		return []
	start = wall_hour(event.start)
	end = _wall_hour_or_none(event.end)
	if not event.days:
		return _single_bounds(event, start, end)
	return _weekly_bounds(event, moment, start, end)


def next_change(events: Iterable[Event], instant: datetime) -> datetime | None:
	"""Prochain début ou fin d'une occurrence après l'instant, ou None : la grille ne change plus.

	Sert à la simulation (https://github.com/dascritch/machincast/issues/21), qui avance d'échéance en échéance.
	"""
	moment = wall_hour(instant)
	after = []
	for event in events:
		for candidate in _event_bounds(event, moment):
			if candidate > moment:
				after.append(candidate)
	if not after:
		return None
	return _instant_of(min(after), instant)


def _instant_of(wall: datetime, instant: datetime) -> datetime:
	"""L'instant où l'heure murale du poste atteint wall, après l'instant
	(https://github.com/dascritch/machincast/issues/566) : dans l'heure répétée du passage à l'heure d'hiver, la seconde
	occurrence quand la première est passée ; dans l'heure sautée du passage à l'heure d'été, la fin du saut, où l'heure
	murale passe déjà wall."""
	first = wall.astimezone()
	if wall_hour(first) != wall:
		return _end_of_skip(wall, first)
	reference = instant
	if reference.tzinfo is None:
		reference = reference.astimezone()
	if first > reference:
		return first
	return wall.replace(fold=1).astimezone()


def _end_of_skip(wall: datetime, after: datetime) -> datetime:
	"""Le premier instant, à la seconde, dont l'heure murale atteint wall, une heure murale sautée : entre l'instant
	lu avec le décalage d'après le saut, encore avant lui, et celui lu avec le décalage d'avant, déjà après."""
	low = wall.replace(fold=1).astimezone()
	high = after
	while high - low > timedelta(seconds=1):
		middle = low + (high - low) / 2
		if wall_hour(middle) >= wall:
			high = middle
		else:
			low = middle
	return (high - timedelta(microseconds=high.microsecond)).astimezone()


FOLLOWING_EVENT_HORIZON = timedelta(days=7)
"""Jusqu'où chercher l'événement suivant (https://github.com/dascritch/machincast/issues/257)."""


def following_event(
	events: Iterable[Event],
	instant: datetime,
	finished_list: Set[tuple[int, datetime | None]] = frozenset(),
	advanced: Occurrence | None = None,
	horizon: timedelta = FOLLOWING_EVENT_HORIZON,
) -> Occurrence | None:
	"""La première occurrence qui commencera après l'instant et prendra l'antenne, jusqu'à l'horizon compris ; None
	sans elle (https://github.com/dascritch/machincast/issues/257). Un fil musical qui reprend, ou une occurrence
	commencée avant l'instant qui retrouve l'antenne, n'en est pas une : c'est ce que fait couper l'événement. Une
	occurrence avancée est l'occurrence en cours : le suivant est celui qui viendra après elle."""
	events = list(events)
	current = active_event(events, instant, finished_list, advanced)
	# En heure murale : sept jours d'horloge, même au changement d'heure.
	departure = wall_hour(instant)
	limit = departure + horizon
	moment = next_change(events, instant)
	while (moment is not None) and (wall_hour(moment) <= limit):
		active = active_event(events, moment, finished_list, advanced)
		if (
			(active is not None)
			and (active.start is not None)
			and (active.start > departure)
			and ((current is None) or (active.key != current.key))
		):
			return active
		moment = next_change(events, moment)
	return None


@dataclass(frozen=True)
class Planned:
	"""Une occurrence prévue, telle que la montre le calendrier (https://github.com/dascritch/machincast/issues/36)."""

	occurrence: Occurrence
	start: datetime
	"""Début dessiné : celui de l'occurrence, ou celui de la période pour un fil musical permanent."""
	end: datetime
	"""Fin dessinée : celle de l'occurrence ; pour une occurrence sans fin, le début suivant d'une priorité égale ou
	plus haute, au plus tard la fin de son jour, à minuit ou à l'heure où commence un jour du calendrier
	(https://github.com/dascritch/machincast/issues/756) ; pour un fil musical permanent, la fin de la période."""
	plays: tuple[tuple[datetime, datetime], ...]
	"""Les moments de la période où l'occurrence serait à l'antenne, dans l'ordre."""
	skipped: bool = False
	"""Une session sautée (https://github.com/dascritch/machincast/issues/273) : elle ne joue rien, ne cache rien."""


def _add_occurrence(
	event: Event,
	deleted: datetime | None,
	start: datetime,
	end: datetime | None,
	occurrences: list[Occurrence],
	skipped_list: list[Occurrence],
) -> None:
	"""Range une occurrence parmi celles qui jouent, ou parmi les sessions sautées ; aucune après la suppression."""
	if (deleted is not None) and (start >= deleted):
		return
	if start.date() in event.skipped_list:
		skipped_list.append(Occurrence(_played(event, start), start, end))
	else:
		occurrences.append(Occurrence(_played(event, start), start, end))


def _collect_occurrences(
	event: Event, de: datetime, a: datetime, occurrences: list[Occurrence], skipped_list: list[Occurrence]
) -> None:
	"""Ajoute aux occurrences, ou aux sessions sautées, celles de l'événement qui touchent la période."""
	deleted = _wall_hour_or_none(event.deleted_at)
	if event.start is None:
		if (deleted is None) or (deleted > de):
			occurrences.append(Occurrence(event, None, None))
		return
	# Une occurrence commencée avant la période peut encore la toucher : autant de jours qu'elle en couvre.
	since = de.date() - timedelta(days=_covered_days(event) + 1)
	for start, end in _occurrences(event, since, a.date() + timedelta(days=1), with_skipped=True):
		_add_occurrence(event, deleted, start, end, occurrences, skipped_list)


def _drawn_ends(
	occurrences: list[Occurrence], a: datetime, day_start: int
) -> dict[tuple[int, datetime | None], datetime]:
	"""La fin dessinée de chaque occurrence, arrêtée à la suppression de son événement s'il l'est."""
	ends = {}
	for drawn in occurrences:
		ends[drawn.key] = _drawn_end(drawn, occurrences, a, day_start)
	for o in occurrences:
		deleted = _wall_hour_or_none(o.event.deleted_at)
		if deleted is not None:
			ends[o.key] = min(ends[o.key], deleted)
	return ends


def _period_bounds(
	occurrences: list[Occurrence], ends: dict[tuple[int, datetime | None], datetime], de: datetime, a: datetime
) -> list[datetime]:
	"""Les bornes de la période et les débuts et fins d'occurrence qui y tombent, dans l'ordre."""
	inner_starts = set()
	for starting in occurrences:
		if (starting.start is not None) and (de < starting.start < a):
			inner_starts.add(starting.start)
	inner_ends = set()
	for ending in occurrences:
		if de < ends[ending.key] < a:
			inner_ends.add(ends[ending.key])
	return sorted({de, a} | inner_starts | inner_ends)


def _attribute_interval(
	occurrences: list[Occurrence],
	ends: dict[tuple[int, datetime | None], datetime],
	plays: dict[tuple[int, datetime | None], list[tuple[datetime, datetime]]],
	departure: datetime,
	arrival: datetime,
) -> None:
	"""L'intervalle entre deux bornes revient à l'occurrence qui l'emporte ; il prolonge son moment précédent s'il le
	suit sans interruption."""
	covering = []
	for o in occurrences:
		if ((o.start is None) or (o.start <= departure)) and (ends[o.key] > departure):
			covering.append(o)
	winning = _winning(covering)
	if winning is None:
		return
	moments = plays[winning.key]
	if (moments) and (moments[-1][1] == departure):
		moments[-1] = (moments[-1][0], arrival)
		return
	moments.append((departure, arrival))


def _attribute_plays(
	occurrences: list[Occurrence], ends: dict[tuple[int, datetime | None], datetime], bounds: list[datetime]
) -> dict[tuple[int, datetime | None], list[tuple[datetime, datetime]]]:
	"""Les moments où chaque occurrence est à l'antenne, dans l'ordre."""
	plays: dict[tuple[int, datetime | None], list[tuple[datetime, datetime]]] = {}
	for kept in occurrences:
		plays[kept.key] = []
	for departure, arrival in zip(bounds, bounds[1:], strict=False):
		_attribute_interval(occurrences, ends, plays, departure, arrival)
	return plays


def plan(events: Iterable[Event], de: datetime, a: datetime, day_start: int = 0) -> list[Planned]:
	"""Les occurrences qui touchent la période [de, a[, en heure murale, et ce que chacune en joue.

	Ce qui joue suit active_event, avec la fin dessinée d'une occurrence sans fin : la durée réelle de sa liste
	n'est connue qu'à la diffusion. Les événements de secours, hors grille, n'y sont pas. Un événement supprimé
	n'a que ses occurrences commencées avant sa suppression, arrêtées à elle
	(https://github.com/dascritch/machincast/issues/269). Une session sautée est montrée à part (Prevue.sautee) : elle
	ne joue rien, et ne compte ni pour ce qui joue, ni pour la fin dessinée d'une autre
	(https://github.com/dascritch/machincast/issues/273). day_start : l'heure où commence un jour du calendrier, où
	s'arrête au plus tard une occurrence sans fin (https://github.com/dascritch/machincast/issues/756).
	"""
	de, a = wall_hour(de), wall_hour(a)
	occurrences: list[Occurrence] = []
	skipped_list: list[Occurrence] = []
	for event in events:
		if event.priority is not Priority.FALLBACK:
			_collect_occurrences(event, de, a, occurrences, skipped_list)
	ends = _drawn_ends(occurrences, a, day_start)
	# Une occurrence hors de la période n'y couvre aucun moment : elle n'y joue pas, et n'y est pas dessinée.
	plays = _attribute_plays(occurrences, ends, _period_bounds(occurrences, ends, de, a))
	planned_list = []
	for kept_occurrence in occurrences:
		planned_list.append(
			Planned(
				kept_occurrence,
				(kept_occurrence.start) or (de),
				ends[kept_occurrence.key],
				tuple(plays[kept_occurrence.key]),
			)
		)
	for skipped_occurrence in skipped_list:
		planned_list.append(
			Planned(
				skipped_occurrence,
				(skipped_occurrence.start) or (de),
				_drawn_end(skipped_occurrence, occurrences, a, day_start),
				(),
				skipped=True,
			)
		)
	return sorted(planned_list, key=lambda p: (p.start, RANKS[p.occurrence.event.priority], p.occurrence.event.id))


def _drawn_end(occurrence: Occurrence, all_: list[Occurrence], a: datetime, day_start: int) -> datetime:
	if occurrence.start is None:
		return a
	if occurrence.end is not None:
		return occurrence.end
	# La fin du jour du calendrier où elle commence : à 2 h, c'est encore la veille, quand un jour commence à 4 h.
	shift = timedelta(hours=day_start)
	day_end = datetime.combine((occurrence.start - shift).date() + timedelta(days=1), datetime.min.time()) + shift
	rank = RANKS[occurrence.event.priority]
	following_list = []
	for other in all_:
		if (other.start is not None) and (other.start > occurrence.start) and (RANKS[other.event.priority] >= rank):
			following_list.append(other.start)
	return min([day_end, *following_list])


def _winning(covering: list[Occurrence]) -> Occurrence | None:
	"""Comme active_event : la plus haute priorité, puis ce qui ne cède pas, puis la dernière modifiée."""
	if not covering:
		return None
	ranks = []
	for ranked in covering:
		ranks.append(RANKS[ranked.event.priority])
	rank = max(ranks)
	equal = []
	for candidate in covering:
		if RANKS[candidate.event.priority] == rank:
			equal.append(candidate)
	kept_list = []
	for equal_occurrence in equal:
		if not _yields(equal_occurrence, equal):
			kept_list.append(equal_occurrence)
	return max(kept_list, key=lambda o: (o.event.modified_at, o.event.id))


def read_grid(
	connection: psycopg.Connection[TupleRow], *, deleted_list: bool = False, since: datetime | None = None
) -> list[Event]:
	"""Événements de la grille, sans les événements de secours ; la connexion a endossé le rôle de la lecture
	(machincast.database.open_connection). Un événement supprimé ne joue plus
	(https://github.com/dascritch/machincast/issues/267) : seul le calendrier les demande (deleted_list), pour leurs
	occurrences d'avant leur suppression. since laisse ceux qui ne comptent plus dans le planning (plan) après cet instant :
	une grille garde des années d'événements passés (https://github.com/dascritch/machincast/issues/1009)."""
	lines = queries.grid_events(connection, deleted_list=deleted_list, since=since)
	return substitute(_events(lines), _substitutions())


def own_events(connection: psycopg.Connection[TupleRow]) -> list[Event]:
	"""Les événements non supprimés, sans les événements de secours, tels qu'enregistrés : sans les substitutions, ceux
	qu'un autre fait jouer compris (https://github.com/dascritch/machincast/issues/703)."""
	return _events(queries.grid_events(connection, deleted_list=False))


def played_elsewhere(connection: psycopg.Connection[TupleRow]) -> frozenset[int]:
	"""Les événements qu'un autre fait jouer, absents de la grille : les émissions d'un créneau en alternance
	(https://github.com/dascritch/machincast/issues/609). Ils ne jouent jamais leur propre créneau
	(https://github.com/dascritch/machincast/issues/702)."""
	events = own_events(connection)
	hidden: set[int] = set()
	for substitution in _substitutions():
		for event in events:
			hidden |= set(substitution.hidden(event))
	return frozenset(hidden)


def slots(events: Sequence[Event]) -> dict[int, tuple[int, ...]]:
	"""Les événements que chacun fait jouer dans son créneau, par identifiant du créneau, dans l'ordre que les plugins
	donnent : les émissions d'un créneau en alternance (https://github.com/dascritch/machincast/issues/757)."""
	found: dict[int, tuple[int, ...]] = {}
	substitutions = _substitutions()
	for event in events:
		chosen: list[int] = []
		for substitution in substitutions:
			for identifier in sorted(substitution.hidden(event)):
				if identifier not in chosen:
					chosen.append(identifier)
		if chosen:
			found[event.id] = tuple(chosen)
	return found


def _substitutions() -> list[Substitution]:
	"""Les substitutions des plugins du binaire ; une réponse d'un autre type est consignée, et laissée."""
	found = []
	for plugin, answer in plugins.active().points.collect(SUBSTITUTIONS):
		if isinstance(answer, Substitution):
			found.append(answer)
		else:
			log.warning(_("plugin “{plugin}”: a substitution of the grid is expected").format(plugin=plugin))
	return found


def substitute(events: Sequence[Event], substitutions: Sequence[Substitution]) -> list[Event]:
	"""Les événements de la grille, sans ceux qu'un autre fait jouer ; celui qui en fait jouer sait, pour chaque jour,
	lequel joue son occurrence (Event.played_by, https://github.com/dascritch/machincast/issues/608), ou quelle session
	passée elle rejoue (https://github.com/dascritch/machincast/issues/691)."""
	by_id: dict[int, Event] = {}
	for each in events:
		by_id[each.id] = each
	hidden: set[int] = set()
	released: dict[int, datetime] = {}
	players: dict[int, list[Substitution]] = {}
	for event in events:
		for substitution in substitutions:
			chosen = substitution.hidden(event)
			if (chosen) or (substitution.replaying is not None):
				players.setdefault(event.id, []).append(substitution)
			_hide(event, chosen, hidden, released)
	resolver = _Resolver(by_id, players)
	kept = []
	for event in events:
		if event.id in released:
			kept.append(resolver.with_players(replace(event, released=released[event.id])))
		if (event.id not in hidden) and (event.id not in released):
			kept.append(resolver.with_players(event))
	return kept


def _hide(event: Event, chosen: Set[int], hidden: set[int], released: dict[int, datetime]) -> None:
	"""Note les événements que cet événement fait jouer : hors grille, ou, s'il est supprimé, libérés à sa suppression,
	le plus tard si plusieurs créneaux supprimés les faisaient jouer (https://github.com/dascritch/machincast/issues/705).
	Un créneau en service l'emporte."""
	if event.deleted_at is None:
		hidden |= set(chosen)
		for identifier in chosen:
			released.pop(identifier, None)
		return
	deletion = wall_hour(event.deleted_at)
	for identifier in chosen:
		if identifier not in hidden:
			released[identifier] = max(released.get(identifier, deletion), deletion)


REPLAYS_DEPTH = 8
"""Une rediffusion d'une rediffusion se suit, jusqu'à tant de sessions en arrière : au-delà, ou en boucle, l'occurrence se
joue elle-même."""


@dataclass(frozen=True)
class _Resolver:
	"""L'événement qui joue une occurrence, de proche en proche : une session rejouée est jouée par ce qui l'a jouée,
	l'émission qu'un créneau en alternance a fait jouer ce jour-là, ou la session que rejouait une autre rediffusion."""

	by_id: Mapping[int, Event]
	players: Mapping[int, list[Substitution]]

	def with_players(self, event: Event) -> Event:
		substitutions = self.players.get(event.id, [])
		if not substitutions:
			return event

		def played_by(day: date) -> Event | None:
			return self.played(event, day, REPLAYS_DEPTH)

		found = replace(event, played_by=played_by)
		replaying = False
		for substitution in substitutions:
			if substitution.replaying is not None:
				replaying = True
		if (not event.days) or (not replaying):
			return found
		spaced = event.occurs

		def occurs(day: date) -> bool:
			if (spaced is not None) and (not spaced(day)):
				return False
			return self.held(event, day)

		return replace(found, occurs=occurs)

	def held(self, event: Event, day: date) -> bool:
		"""L'occurrence d'un événement qui revient, qui commence ce jour, a-t-elle une session à rejouer : la session
		que rejoue une rediffusion a-t-elle eu lieu ? Une session sautée, ou un jour que sa source ne joue pas, n'en
		laisse pas : le créneau revient à ce qui est en dessous."""
		for substitution in self.players.get(event.id, []):
			if substitution.replaying is not None:
				replay = substitution.replaying(event, day)
				if replay is not None:
					source = self.by_id.get(replay.event)
					return (source is not None) and (_holds_session(source, replay.day))
		return True

	def played(self, event: Event, day: date, depth: int) -> Event | None:
		"""L'événement qui joue l'occurrence de cet événement qui commence ce jour ; None, il la joue lui-même."""
		for substitution in self.players.get(event.id, []):
			if substitution.replaying is not None:
				replay = substitution.replaying(event, day)
				if replay is not None:
					return self.replayed(replay, depth)
			chosen = substitution.playing(event, day)
			if (chosen is not None) and (chosen in self.by_id):
				return self.by_id[chosen]
		return None

	def replayed(self, replay: Replay, depth: int) -> Event | None:
		"""L'événement qui a joué la session rejouée, et cette session ; None s'il n'est plus en base, ou trop loin."""
		source = self.by_id.get(replay.event)
		if (source is None) or (depth <= 0):
			return None
		played = (self.played(source, replay.day, depth - 1)) or (source)
		start, end = _session(source, replay.day)
		session = Replay(played.id, replay.day, replay.sounds, start, end)
		if played.replaying is not None:
			session = replace(played.replaying, sounds=replay.sounds)
		return replace(played, played_by=None, replaying=session)


def _holds_session(event: Event, day: date) -> bool:
	"""Une session de l'événement a commencé ce jour, ni sautée, ni d'après sa suppression."""
	if event.start is None:
		return False
	start = wall_hour(event.start)
	if not _starts_on(event, day, start.date()):
		return False
	return (event.deleted_at is None) or (datetime.combine(day, start.time()) < wall_hour(event.deleted_at))


def _session(event: Event, day: date) -> tuple[datetime | None, datetime | None]:
	"""Le début et la fin, en heure murale, de la session de l'événement qui commence ce jour ; sa fin, None sans fin."""
	if event.start is None:
		return None, None
	first = wall_hour(event.start)
	start = datetime.combine(day, first.time())
	if event.end is None:
		return start, None
	return start, start + (wall_hour(event.end) - first)


def read_event(connection: psycopg.Connection[TupleRow], identifier: int) -> Event | None:
	"""Un événement, quelle que soit sa priorité : par exemple l'événement de secours d'un stream."""
	return next(iter(_events(queries.event(connection, identifier))), None)


def _events(lines: list[TupleRow]) -> list[Event]:
	events = []
	for (
		identifier,
		name,
		priority,
		start,
		end,
		days,
		modified_at,
		deleted_at,
		skipped_list,
		end_of_list,
		end_fallback,
		stream_fallback,
		properties,
	) in lines:
		day_list = []
		if isinstance(days, list):
			day_names = days
		else:
			day_names = []
		for day in day_names:
			day_list.append(DAYS.index(str(day)))
		skipped_days = []
		if isinstance(skipped_list, list):
			skipped_values = skipped_list
		else:
			skipped_values = []
		for day in skipped_values:
			if isinstance(day, date):
				skipped_days.append(day)
		if isinstance(start, datetime):
			known_start = start
		else:
			known_start = None
		if isinstance(end, datetime):
			known_end = end
		else:
			known_end = None
		if isinstance(modified_at, datetime):
			known_modification = modified_at
		else:
			known_modification = NEVER
		if isinstance(deleted_at, datetime):
			known_deletion = deleted_at
		else:
			known_deletion = None
		events.append(
			Event(
				id=int(str(identifier)),
				name=str(name),
				priority=Priority(str(priority)),
				start=known_start,
				end=known_end,
				days=frozenset(day_list),
				modified_at=known_modification,
				skipped_list=frozenset(skipped_days),
				deleted_at=known_deletion,
				end_of_list=str(end_of_list),
				end_fallback=integer_or_none(end_fallback),
				stream_fallback=integer_or_none(stream_fallback),
				properties=_mapping(properties),
			)
		)
	return _spaced(events, _substitutions())


def _spaced(events: list[Event], substitutions: Sequence[Substitution]) -> list[Event]:
	"""Chaque événement qui revient, avec les jours où le joue un plugin qui l'espace (Event.occurs)."""
	spaced = []
	for event in events:
		deciding = []
		for substitution in substitutions:
			if substitution.occurs is not None:
				deciding.append(substitution.occurs)
		spaced.append(_with_occurs(event, deciding))
	return spaced


def _with_occurs(event: Event, deciding: list[Callable[[Event, date], bool | None]]) -> Event:
	"""L'événement, qui joue un jour qu'aucun plugin ne lui refuse (False) ; None, le plugin ne l'espace pas."""
	if (not event.days) or (not deciding):
		return event

	def occurs(day: date) -> bool:
		return all(decide(event, day) is not False for decide in deciding)

	return replace(event, occurs=occurs)


def _mapping(value: object) -> Mapping[str, object]:
	if isinstance(value, dict):
		return value
	return {}
