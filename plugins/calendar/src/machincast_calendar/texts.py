"""Les textes du calendrier, en anglais, et leur traduction, dans la langue de MachinCast
(https://github.com/dascritch/machincast/issues/662). Le catalogue de MachinCast ne relève que son propre code : le
plugin garde le sien."""

from machincast import i18n

TRANSLATIONS: dict[str, dict[str, str]] = {
	"fr": {
		"Hours and priority in the blocks, by week": "Heures et priorité dans les blocs, par semaine",
		"Metadata to show": "Métadonnées à montrer",
		"By week": "Par semaine",
		"By day": "Par jour",
		"Typical week": "Semaine type",
		"Public names": "Noms publics",
		"Internal names": "Noms internes",
		"Include the cancelled sessions, marked “(cancelled)”": "Inclure les sessions annulées, marquées « (annulée) »",
		"Mark the reruns: “(rerun of 02/12/2026)”": "Indiquer les rediffusions : « (rediffusion du 02/12/2026) »",
		"Colours of the shows, when a plugin gives them": "Couleurs des émissions, quand un plugin les donne",
		"PDF, to print": "PDF, pour l'imprimer",
		"HTML, for a web page": "HTML, pour une page web",
		"CSV, for a spreadsheet": "CSV, pour un tableur",
		"Export…": "Exporter…",
		"Keep these settings for the next exports": "Garder ces réglages pour les prochains exports",
		"The settings are not kept: {error}": "Les réglages ne sont pas gardés : {error}",
		"Kept in the database, for every computer of the station: the period starts again on the {day} of its week": (
			"Gardés en base, pour tous les postes de la station : la période repart du {day} de sa semaine"
		),
		"From {lowest}, the oldest day the database keeps, to {highest}.": (
			"Du {lowest}, le jour le plus ancien que garde la base, au {highest}."
		),
		"Layout": "Présentation",
		"Names": "Noms",
		"From": "Du",
		"To": "Au",
		"Format": "Format",
		"Export the schedule": "Exporter le planning",
		"The schedule cannot be exported: {error}": "Le planning ne peut être exporté : {error}",
		"{count} sessions exported to {path}.": "{count} sessions exportées dans {path}.",
		" (rerun of {day})": " (rediffusion du {day})",
		" (cancelled)": " (annulée)",
		"Schedule from {first} to {last}": "Planning du {first} au {last}",
		"Week of {day}": "Semaine du {day}",
		"No show": "Aucune émission",
		"Start": "Début",
		"End": "Fin",
		"Show": "Émission",
		"Special": "Spécial",
		"Day": "Jour",
		"Priority": "Priorité",
		"Rerun of": "Rediffusion du",
		"Cancelled": "Annulée",
		"Colour": "Couleur",
		"yes": "oui",
	},
}


def t(text: str) -> str:
	"""Le texte dans la langue de MachinCast, s'il est traduit ; sinon en anglais."""
	return TRANSLATIONS.get(i18n.current(), {}).get(text, text)
