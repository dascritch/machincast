"""Les textes des émissions en alternance, en anglais, et leur traduction, dans la langue de MachinCast
(https://github.com/dascritch/machincast/issues/609). Le catalogue de MachinCast ne relève que son propre code : le
plugin garde le sien."""

from machincast import i18n

TRANSLATIONS: dict[str, dict[str, str]] = {
	"fr": {
		"Shows that share the slot": "Émissions qui se partagent le créneau",
		"Choice of {day} in the alternation of “{slot}”, which no longer has a session that day": (
			"Choix du {day} dans l'alternance de « {slot} », qui n'a plus de session ce jour-là"
		),
		"Choice of {day} in the alternation of “{slot}”, for a show that is no longer in it": (
			"Choix du {day} dans l'alternance de « {slot} », pour une émission qui n'y est plus"
		),
		"Create a show on this shared slot": "Créer une émission sur ce créneau partagé",
		"Cancel the creation": "Annuler la création",
		"A new show, created with the event, on its slot: fill in its play list in its own card afterwards": (
			"Une nouvelle émission, créée avec l'événement, sur son créneau : remplissez ensuite sa liste de lecture"
			" dans sa propre fiche"
		),
		"Name of the show": "Nom de l'émission",
		"A name is required.": "Un nom est demandé.",
		"Another event is already called “{name}”.": "Un autre événement s'appelle déjà « {name} ».",
		"{name} (to create)": "{name} (à créer)",
		"{first} and {last}": "{first} et {last}",
		"on {day}": "le {day}",
		"from {start} to {end}": "de {start} à {end}",
		"from {start} on": "à partir de {start}",
		"This show shares the slot “{name}”, {when}.": "Cette émission partage le créneau « {name} », {when}.",
		"The show of this card": "L'émission de cette fiche",
		"Shared slot": "Créneau partagé",
		"Next broadcast": "Prochain passage",
		"Show": "Émission",
		"Double-click to open the card of “{name}”": "Double-cliquez pour ouvrir la fiche de « {name} »",
		"Chosen by hand": "Choisie à la main",
		"Outside the rotation": "Hors de la rotation",
		"Every third week": "Une semaine sur trois",
		"Every fourth week": "Une semaine sur quatre",
		"{rank} week of {count}": "{rank} semaine sur {count}",
		"Rhythm": "Rythme",
		"Rotation": "Rotation",
		"Monthly, by the week of the month": "Par mois, selon la semaine du mois",
		"Fortnightly, every other week": "Par quinzaine, une semaine sur deux",
		"{rank} week of the fortnight": "{rank} semaine de la quinzaine",
		"{week}, including {day}": "{week}, dont le {day}",
		"Coming broadcasts": "Passages à venir",
		"{rank} {day} of the month": "{rank} {day} du mois",
		"week {rank} of the month": "{rank} semaine du mois",
		"1st": "1er",
		"2nd": "2e",
		"3rd": "3e",
		"4th": "4e",
		"5th": "5e",
		"1st (feminine)": "1re",
		"— the event itself": "— l'événement lui-même",
		"According to the rotation: {name}": "Selon la rotation : {name}",
		"Save the event to see its coming broadcasts.": "Enregistrez l'événement pour voir ses passages à venir.",
		"Choose at least one show that shares the slot.": "Choisissez au moins une émission qui partage le créneau.",
		"No show or special to share the slot: create them first.": (
			"Aucune émission ni spécial pour partager le créneau : créez-les d'abord."
		),
		# https://github.com/dascritch/machincast/issues/661
		"Recurrence": "Récurrence",
		"Weekly": "Hebdomadaire",
		"Alternating slot": "Créneau en alternance",
		"Fortnightly": "Quinzomadaire",
		"Every 3 weeks": "Toutes les 3 semaines",
		"Every 4 weeks": "Toutes les 4 semaines",
		"Monthly": "Mensuel",
		"Even week": "Semaine paire",
		"Odd week": "Semaine impaire",
		"Week {rank}": "Semaine {rank}",
		"even week": "semaine paire",
		"odd week": "semaine impaire",
		"week {rank} of {count}": "semaine {rank} sur {count}",
		"{days}, {week}": "{days}, {week}",
		"“{slot}”: {rule}": "« {slot} » : {rule}",
		"How often the event plays, on the days of the recurrence": (
			"À quel rythme l'événement joue, les jours de la récurrence"
		),
		"Tick a day of the week first: the event recurs on the days of the recurrence": (
			"Cochez d'abord un jour de la semaine : l'événement revient les jours de la récurrence"
		),
		"Tick a day of the week: the event recurs on the days of the recurrence.": (
			"Cochez un jour de la semaine : l'événement revient les jours de la récurrence."
		),
		"Coming weeks": "Semaines à venir",
		"Week": "Semaine",
		"Broadcast": "Diffusion",
		"week of {day}": "semaine du {day}",
		"No session": "Pas de session",
		"Does not play": "Ne joue pas",
		"Cancelled": "Annulée",
		"Plays": "Joue",
		"Schedule a session": "Programmer une session",
		"Reinstate this session": "Rétablir cette session",
		"Cancel this session": "Annuler cette session",
		"Session of “{name}” of {day} cancelled.": "Session de « {name} » du {day} annulée.",
		"Session of “{name}” of {day} reinstated.": "Session de « {name} » du {day} rétablie.",
		"{name} (session scheduled on {day})": "{name} (session programmée le {day})",
		"Session not scheduled: it would overlap “{other}” on {day}.": (
			"Session non programmée : elle chevaucherait « {other} » le {day}."
		),
		"Session of “{name}” scheduled on {day}.": "Session de « {name} » programmée le {day}.",
	},
}


def t(text: str) -> str:
	"""Le texte dans la langue de MachinCast, s'il est traduit ; sinon en anglais."""
	return TRANSLATIONS.get(i18n.current(), {}).get(text, text)
