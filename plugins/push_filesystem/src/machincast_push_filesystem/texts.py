"""Les textes du plugin « push_filesystem », en anglais, et leur traduction, dans la langue de MachinCast."""

from machincast import i18n

TRANSLATIONS: dict[str, dict[str, str]] = {
	"fr": {
		"Directory of the computer": "Répertoire du poste",
		"invalid file name: {name}": "nom de fichier invalide : {name}",
		"written in {directory}": "écrit dans {directory}",
		"not an absolute path: {directory}": "pas un chemin absolu : {directory}",
		"{directory}: the network share is not mounted, nothing is written": (
			"{directory} : le partage réseau n'est pas monté, rien n'est écrit"
		),
		"MachinCast never writes a sound file: {name}": "MachinCast n'écrit jamais un fichier sonore : {name}",
		"{directory}: directory not found; MachinCast does not create it": (
			"{directory} : répertoire introuvable ; MachinCast ne le crée pas"
		),
		"{directory}: the account “{account}” cannot write in it": (
			"{directory} : le compte « {account} » ne peut pas y écrire"
		),
		"Directory": "Répertoire",
		"empty: a trial, in /tmp": "vide : un essai, dans /tmp",
		"Only if a network share is mounted there": "Seulement si un partage réseau y est monté",
		"The broadcast service writes there, with its own account: it needs the right to. Without a directory,"
		" nothing is published: the documents are written in /tmp/machincast-push-…, to look at them.": (
			"Le service de diffusion y écrit, sous son propre compte : il lui en faut le droit. Sans répertoire, rien"
			" n'est publié : les documents sont écrits dans /tmp/machincast-push-…, pour les regarder."
		),
		"Choose the directory…": "Choisir le répertoire…",
		"Where to publish the documents": "Où publier les documents",
	},
}


def t(text: str) -> str:
	return TRANSLATIONS.get(i18n.current(), {}).get(text, text)
