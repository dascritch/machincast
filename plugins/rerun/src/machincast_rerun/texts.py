"""Les textes des rediffusions, en anglais, et leur traduction, dans la langue de MachinCast
(https://github.com/dascritch/machincast/issues/664). Le catalogue de MachinCast ne relève que son propre code : le
plugin garde le sien."""

from machincast import i18n

TRANSLATIONS: dict[str, dict[str, str]] = {
	"fr": {
		"The same day": "Le même jour",
		"D+{offset}": "J+{offset}",
		"D+{offset} ({day})": "J+{offset} ({day})",
		"its same sounds": "ses mêmes sonores",
		"its list": "sa liste",
		"Its same sounds": "Ses mêmes sonores",
		"Its list, drawn again": "Sa liste, tirée de nouveau",
		"After each session": "Après chaque session",
		"Once, after the session of {day}": "Une seule fois, après la session du {day}",
		"Remove": "Retirer",
		"at": "à",
		"Reruns": "Rediffusions",
		"Add a rerun": "Ajouter une rediffusion",
		"Each rerun replays the previous session of this event, a few days later: its same sounds, or its list, drawn"
		" again. It does not play after a cancelled session.": (
			"Chaque rediffusion rejoue la session précédente de cet événement, quelques jours plus tard : ses mêmes"
			" sonores, ou sa liste, tirée de nouveau. Elle ne joue pas après une session annulée."
		),
		"an event that is no longer in the database": "un événement qui n'est plus en base",
		"Rerun of “{name}”, {offset}: {mode}. Its settings are those of the replayed session.": (
			"Rediffusion de « {name} », {offset} : {mode}. Ses réglages sont ceux de la session rejouée."
		),
		"Only a show or a special is rerun.": "Seule une émission ou un spécial se rediffuse.",
		"Give the event a start, to rerun its sessions.": "Donnez un début à l'événement, pour rediffuser ses sessions.",
		"The rerun of {day} at {hour} overlaps “{name}”, of the same priority or higher.": (
			"La rediffusion du {day} à {hour} chevauche « {name} », de même priorité ou plus haute."
		),
		"{name} (rerun {offset}, {hour})": "{name} (rediffusion {offset}, {hour})",
		"{name} (rerun of {day}, {hour})": "{name} (rediffusion du {day}, {hour})",
		"Rerun of “{name}”, {offset}": "Rediffusion de « {name} », {offset}",
	},
}


def t(text: str) -> str:
	"""Le texte dans la langue de MachinCast, s'il est traduit ; sinon en anglais."""
	return TRANSLATIONS.get(i18n.current(), {}).get(text, text)
