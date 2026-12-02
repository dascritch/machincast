"""Les textes de l'imprévu vers un feed, en anglais, et leur traduction, dans la langue de MachinCast
(https://github.com/dascritch/machincast/issues/473). Le catalogue de MachinCast ne relève que son propre code : le
plugin garde le sien."""

from machincast import i18n

TRANSLATIONS: dict[str, dict[str, str]] = {
	"fr": {
		"towards a feed…": "vers un feed…",
		"Cut towards the feed": "Couper vers le feed",
		"Breaking event towards a feed": "Imprévu vers un feed",
		"Name": "Nom",
		"Public title": "Titre public",
		"Pre-listen": "Pré-écoute",
		"Cancel": "Annuler",
		"Until the next show, “{name}”, on {moment}": "Jusqu'à la prochaine émission, « {name} », le {moment}",
		"Buffer: {filling} % of {seconds} s": "Mémoire tampon : {filling} % de {seconds} s",
		"The stream does not answer: {error}": "Le flux ne répond pas : {error}",
		"Feed": "Feed",
		"On air": "À l'antenne",
		"Breaking {feed}": "Imprévu {feed}",
		"Until the next show, “{name}”, at {hour}": "Jusqu'à la prochaine émission, « {name} », à {hour}",
		"Until the next show": "Jusqu'à la prochaine émission",
		"No show within seven days.": "Aucune émission dans les sept jours.",
		"For": "Pendant",
		" hours": " heures",
		"Until the feed stops": "Jusqu'à la coupure du feed",
		"The breaking event goes before every other event, at once: its list is the stream of the feed. Without end,"
		" the antenna comes back to what is under it when the stream stops.": (
			"L'imprévu passe avant tout autre événement, aussitôt : sa liste est le stream du feed. Sans fin, l'antenne"
			" revient à ce qui est en dessous quand le stream s'arrête."
		),
		"No feed has an active stream.": "Aucun feed n'a de stream actif.",
		"Give the breaking event a name.": "Donnez un nom à l'imprévu.",
		"The name “{name}” is already taken.": "Le nom « {name} » est déjà pris.",
		"Without database: {error}": "Sans base : {error}",
		"The breaking event “{name}” takes the antenna, on the feed “{feed}”.": (
			"L'imprévu « {name} » prend l'antenne, sur le feed « {feed} »."
		),
	}
}


def t(text: str) -> str:
	"""Le texte dans la langue de MachinCast, sinon en anglais."""
	return TRANSLATIONS.get(i18n.current(), {}).get(text, text)
