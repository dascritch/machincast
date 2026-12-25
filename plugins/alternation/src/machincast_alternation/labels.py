"""Les noms des rythmes et des rangs de la rotation des émissions en alternance
(https://github.com/dascritch/machincast/issues/609) : « 1er mercredi du mois », « 2e semaine de la quinzaine »,
« 3e semaine sur 4 », et la règle qui fait jouer une émission, « 1er et 3e mercredis du mois ».
"""

from datetime import date

from machincast.i18n import short_date
from machincast.shared import grid
from machincast_alternation import rotation
from machincast_alternation.texts import t

RANKS = ("1st", "2nd", "3rd", "4th", "5th")
MODE_LABELS = {
	rotation.MONTHLY: "Monthly, by the week of the month",
	rotation.FORTNIGHTLY: "Fortnightly, every other week",
	rotation.THREE_WEEKLY: "Every third week",
	rotation.FOUR_WEEKLY: "Every fourth week",
}


FEMININE = {"1er": "1re"}
"""Le rang d'une semaine, féminin en français, quand il diffère de celui d'un jour ; l'anglais n'a qu'une forme
(https://github.com/dascritch/machincast/issues/1022)."""


def ordinal(rank: int, *, feminine: bool = False) -> str:
	"""1er, 2e… ; 1re pour « semaine »."""
	text = t(RANKS[rank - 1])
	if feminine:
		return FEMININE.get(text, text)
	return text


def listed(parts: list[str]) -> str:
	"""« A », « A et B », « A, B et C »."""
	if len(parts) <= 1:
		return "".join(parts)
	return t("{first} and {last}").format(first=", ".join(parts[:-1]), last=parts[-1])


def _ordinals(ranks: list[int], *, feminine: bool) -> str:
	found = []
	for rank in ranks:
		found.append(ordinal(rank, feminine=feminine))
	return listed(found)


def rank_label(rank: int, day: int | None) -> str:
	"""« 1er mercredi du mois », ou « 1re semaine du mois » pour un événement de plusieurs jours, ou sans jour."""
	return ranks_label([rank], day)


def ranks_label(ranks: list[int], day: int | None) -> str:
	"""« 1er et 3e mercredi du mois », ou « 1re et 3e semaine du mois »."""
	if day is None:
		return t("{rank} week of the month").format(rank=_ordinals(ranks, feminine=True))
	return t("{rank} {day} of the month").format(rank=_ordinals(ranks, feminine=False), day=grid.day_in_text(day))


def cycle_ranks(ranks: list[int], period: int) -> str:
	"""« 1re semaine de la quinzaine », « 1re et 3e semaine sur 4 »."""
	if period == 2:
		return t("{rank} week of the fortnight").format(rank=_ordinals(ranks, feminine=True))
	return t("{rank} week of {count}").format(rank=_ordinals(ranks, feminine=True), count=period)


def cycle_label(rank: int, period: int, following: date | None) -> str:
	"""« 1re semaine de la quinzaine, dont le 16/12/2026 » : son prochain passage, s'il est connu."""
	text = cycle_ranks([rank], period)
	if following is None:
		return text
	return t("{week}, including {day}").format(week=text, day=short_date(following))


def rule(alternation: rotation.Alternation, show: int, day: int | None) -> str:
	"""Ce qui fait jouer cette émission : les rangs de la rotation où elle est, sinon un choix à la main, sinon
	rien."""
	ranks = rotation.ranks_of(alternation, show)
	if ranks:
		period = rotation.PERIODS.get(alternation.mode)
		if period is None:
			return ranks_label(ranks, day)
		return cycle_ranks(ranks, period)
	if show in alternation.choices.values():
		return t("Chosen by hand")
	return t("Outside the rotation")


# ─── Le rythme de la récurrence d'un événement (https://github.com/dascritch/machincast/issues/661) ───

WEEKLY = "weekly"
"""Chaque semaine : sans le plugin."""
SLOT = "slot"
"""Le créneau en alternance : l'événement méta."""
RECURRENCES = (WEEKLY, SLOT, *rotation.FREQUENCIES)
"""Les choix du rythme de la récurrence, dans l'ordre de la fiche."""
RECURRENCE_LABELS = {
	WEEKLY: "Weekly",
	SLOT: "Alternating slot",
	rotation.FORTNIGHTLY: "Fortnightly",
	rotation.THREE_WEEKLY: "Every 3 weeks",
	rotation.FOUR_WEEKLY: "Every 4 weeks",
	rotation.MONTHLY: "Monthly",
}


def week_choices(mode: str, day: int | None) -> list[tuple[str, int]]:
	"""Les semaines d'un rythme, dans l'ordre de la fiche : paire puis impaire, semaine 1, 2…, ou le 1er jeudi du
	mois…"""
	if mode == rotation.FORTNIGHTLY:
		return [(t("Even week"), 2), (t("Odd week"), 1)]
	if mode == rotation.MONTHLY:
		found = []
		for rank in rotation.WEEKS:
			found.append((rank_label(rank, day), rank))
		return found
	choices = []
	for rank in rotation.RANKS[mode]:
		choices.append((t("Week {rank}").format(rank=rank), rank))
	return choices


def frequency_label(frequency: rotation.Frequency, day: int | None) -> str:
	"""« semaine paire », « semaine 2 sur 3 », « 1er mercredi du mois »."""
	if frequency.mode == rotation.FORTNIGHTLY:
		if frequency.week == 2:
			return t("even week")
		return t("odd week")
	period = rotation.PERIODS.get(frequency.mode)
	if period is not None:
		return t("week {rank} of {count}").format(rank=frequency.week, count=period)
	return rank_label(frequency.week, day)
