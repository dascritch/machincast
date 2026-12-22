"""Les textes de l'imprévu vers un feed, en anglais, et leur traduction, dans la langue de MachinCast
(https://github.com/dascritch/machincast/issues/473). Le catalogue de MachinCast ne relève que son propre code : le
plugin garde le sien."""

from machincast import i18n

TRANSLATIONS: dict[str, dict[str, str]] = {
	"fr": {
		"towards a feed…": "vers un feed…",
		"Cut towards the feed": "Couper vers le feed",
		"Breaking event towards a feed": "Imprévu vers un feed",
		"Public title": "Titre public",
		"breaking feed: the ended breaking event stays: {error}": (
			"imprévu vers un feed : l'imprévu terminé reste : {error}"
		),
		"Pre-listen": "Pré-écoute",
		"Cancel the breaking event": "Annuler l'imprévu",
		"Until the next show, “{name}”, on {moment}": "Jusqu'à la prochaine émission, « {name} », le {moment}",
		"Buffer: {filling} % of {seconds} s": "Mémoire tampon : {filling} % de {seconds} s",
		"The stream does not answer: {error}": "Le flux ne répond pas : {error}",
		"Feed": "Feed",
		"On air": "À l'antenne",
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
		"No feed in the database.": "Aucun feed en base.",
		"Audio input, without buffer": "Entrée audio, sans mémoire tampon",
		"Without database: {error}": "Sans base : {error}",
		"The breaking event “{name}” takes the antenna, on the feed “{feed}”.": (
			"L'imprévu « {name} » prend l'antenne, sur le feed « {feed} »."
		),
	}
}


def t(text: str) -> str:
	"""Le texte dans la langue de MachinCast, sinon en anglais."""
	return TRANSLATIONS.get(i18n.current(), {}).get(text, text)
