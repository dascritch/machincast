"""Les textes du rappel des sauvegardes, en anglais, et leur traduction, dans la langue de MachinCast
(https://github.com/dascritch/machincast/issues/828). Le catalogue de MachinCast ne relève que son propre code : le plugin
garde le sien."""

from datetime import datetime

from machincast import i18n

TRANSLATIONS: dict[str, dict[str, str]] = {
	"fr": {
		"Backup to redo, “Maintenance” menu: {to_redo}. Also copy your sounds off this computer.": (
			"Sauvegarde à refaire, menu « Maintenance » : {to_redo}. Copiez aussi vos sonores hors de cet ordinateur."
		),
		"“{name}” (never done)": "«\u00a0{name}\u00a0» (jamais fait)",
		"“{name}” ({days} days ago)": "«\u00a0{name}\u00a0» (il y a {days} jours)",
		"never": "jamais",
		"Remind me later": "Me le rappeler plus tard",
		"Backup reminder: {error}": "Rappel P.R.A. : {error}",
		"MachinCast can be reinstalled after a breakdown from an export of its database and of its parameters, and from"
		" your sounds. This plugin reminds you to redo the exports that are too old; it copies nothing itself.": (
			"Après une panne, MachinCast se réinstalle à partir d'un export de sa base et de ses paramètres, et de vos"
			" sonores. Ce plugin rappelle de refaire les exports trop vieux ; il ne copie rien lui-même."
		),
		"Last export of the database": "Dernier export de la base",
		"Last export of the parameters": "Dernier export des paramètres",
		"Remind after": "Rappeler après",
		"“Remind me later” waits": "« Me le rappeler plus tard » attend",
		" days": " jours",
		"delays of the reminder": "délais du rappel",
		"Save": "Enregistrer",
		"Saved.": "Enregistré.",
		"Without database: {error}": "Sans base : {error}",
	}
}


def t(text: str) -> str:
	"""Le texte dans la langue de MachinCast, sinon en anglais."""
	return TRANSLATIONS.get(i18n.current(), {}).get(text, text)


def entry(name: str, exported: datetime | None, now: datetime) -> str:
	"""« Exporter la base… » (il y a 34 jours), ou (jamais fait). Un export à refaire a toujours plusieurs jours."""
	if exported is None:
		return t("“{name}” (never done)").format(name=name)
	return t("“{name}” ({days} days ago)").format(name=name, days=(now - exported).days)
