"""Les textes du rappel des sauvegardes, en anglais, et leur traduction, dans la langue de MachinCast
(https://github.com/dascritch/machincast/issues/828). Le catalogue de MachinCast ne relève que son propre code : le plugin
garde le sien."""

from collections.abc import Mapping
from datetime import datetime

from machincast import i18n
from machincast_backup_reminder.reminder import DATABASE, PARAMETERS

TRANSLATIONS: dict[str, dict[str, str]] = {
	"fr": {
		"Backup to redo ({ages}). “Maintenance” menu: {entries}. Also copy your sounds off this computer.": (
			"Sauvegarde à refaire ({ages}). Menu « Maintenance » : {entries}. Copiez aussi vos sonores hors de cet"
			" ordinateur."
		),
		"{kind}: {age}": "{kind} : {age}",
		"; ": " ; ",
		"“{entry}”": "«\u00a0{entry}\u00a0»",
		"database": "base de données",
		"parameters": "paramètres",
		"never": "jamais",
		"{days} days ago": "il y a {days} jours",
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
		"Save": "Enregistrer",
		"Saved.": "Enregistré.",
		"Without database: {error}": "Sans base : {error}",
	}
}

NAMES = {DATABASE: "database", PARAMETERS: "parameters"}
"""Ce qui est à refaire, à traduire."""


def t(text: str) -> str:
	"""Le texte dans la langue de MachinCast, sinon en anglais."""
	return TRANSLATIONS.get(i18n.current(), {}).get(text, text)


def age(exports: Mapping[str, datetime], kind: str, now: datetime) -> str:
	"""« base de données : il y a 34 jours », ou « jamais ». Un export à refaire a toujours plusieurs jours."""
	found = t("never")
	if kind in exports:
		found = t("{days} days ago").format(days=(now - exports[kind]).days)
	return t("{kind}: {age}").format(kind=t(NAMES[kind]), age=found)
