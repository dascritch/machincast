"""Les textes de l'audit des rotations, en anglais, et leur traduction, dans la langue de MachinCast
(https://github.com/dascritch/machincast/issues/433). Le catalogue de MachinCast ne relève que son propre code : le
plugin garde le sien."""

from machincast import i18n
from machincast_rotation_audit.estimate import LONG, SHORT, UNKNOWN, WITHIN

TRANSLATIONS: dict[str, dict[str, str]] = {
	"fr": {
		"Event": "Événement",
		"Bank": "Banque",
		"Titles": "Titres",
		"Per cycle": "Par cycle",
		"Interval": "Intervalle",
		"Per week": "Par semaine",
		"Watched": "Surveillée",
		"Target": "Visé",
		"Margin": "Marge",
		"State": "État",
		"Too short": "Trop courte",
		"Too long": "Trop longue",
		"Within the margin": "Dans la marge",
		"Unknown": "Inconnu",
		"unknown": "inconnu",
		"Save": "Enregistrer",
		"Saved.": "Enregistré.",
		"No event has a play list.": "Aucun événement n'a de liste de lecture.",
		"Without database: {error}": "Sans base : {error}",
		"The estimated time between two plays of a same title of each bank of the list of the event, and the plays of"
		" a title per week, for the list on air 24/7. Each watched bank has its target interval and its margin, in"
		" hours: its card warns of a rotation outside them, without refusing anything.": (
			"Le temps estimé entre deux passages d'un même titre de chaque banque de la liste de l'événement, et les"
			" passages d'un titre par semaine, pour la liste diffusée 24/24 et 7/7. Chaque banque surveillée a son"
			" intervalle visé et sa marge, en heures : sa fiche avertit d'une rotation hors de la marge, sans rien"
			" refuser."
		),
		"Rotation too short: a title of “{bank}” plays about every {interval} in “{event}”, for {target} ± {margin}"
		" targeted.": (
			"Rotation trop courte : un titre de « {bank} » passe environ toutes les {interval} dans « {event} », pour"
			" {target} ± {margin} visées."
		),
		"Rotation too long: a title of “{bank}” plays about every {interval} in “{event}”, for {target} ± {margin}"
		" targeted.": (
			"Rotation trop longue : un titre de « {bank} » passe environ toutes les {interval} dans « {event} », pour"
			" {target} ± {margin} visées."
		),
	}
}

STATES = {SHORT: "Too short", LONG: "Too long", WITHIN: "Within the margin", UNKNOWN: "Unknown"}
"""L'état d'une rotation surveillée, à traduire."""


def t(text: str) -> str:
	"""Le texte dans la langue de MachinCast, sinon en anglais."""
	return TRANSLATIONS.get(i18n.current(), {}).get(text, text)


def duration(seconds: float | None) -> str:
	"""« 2 h 05 » ; « inconnu » pour None."""
	if seconds is None:
		return t("unknown")
	minutes = round(seconds / 60)
	return t("{hours} h {minutes:02d}").format(hours=minutes // 60, minutes=minutes % 60)


def hours(value: float) -> str:
	"""Des heures, « 1 h 30 » pour 1,5."""
	return duration(value * 3600)


def per_week(value: float | None) -> str:
	"""« 84,0 » ; « inconnu » pour None."""
	if value is None:
		return t("unknown")
	return i18n.decimal(f"{value:.1f}")
