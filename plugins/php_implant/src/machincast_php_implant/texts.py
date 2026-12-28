"""Les textes du plugin « php_implant », en anglais, et leur traduction, dans la langue de MachinCast
(https://github.com/dascritch/machincast/issues/1138)."""

from machincast import i18n

TRANSLATIONS: dict[str, dict[str, str]] = {
	"fr": {
		"The PHP implant cannot be generated: {error}": "L'implant PHP ne peut être généré : {error}",
		"The PHP implant of “{destination}” takes file names of 4 to 16 letters, digits or _, and the extension xml,"
		" json, html, svg, csv, jpg or ics: {name}": (
			"L'implant PHP de « {destination} » prend des noms de fichier de 4 à 16 lettres, chiffres ou _, et"
			" l'extension xml, json, html, svg, csv, jpg ou ics : {name}"
		),
		"PHP implant": "Implant PHP",
		"Generate the PHP implant…": "Générer l'implant PHP…",
		"Generate the PHP implant again…": "Regénérer l'implant PHP…",
		"This implant is version {found}, and the plugin is at version {current}: generate it again, then replace it"
		" on the web server.": (
			"Cet implant est de la version {found}, et le plugin en est à la version {current} : regénérez-le, puis"
			" remplacez-le sur le serveur web."
		),
		"Version {version}: {change}": "Version {version} : {change}",
		"the implant tells its version, so that MachinCast knows when to replace it.": (
			"l'implant donne sa version, pour que MachinCast sache quand le remplacer."
		),
		"PHP implant version {version}": "implant PHP version {version}",
		"The PHP implant on the server is version {found}, and the plugin is at version {current}: generate it"
		" again, then replace it on the web server.": (
			"L'implant PHP posé sur le serveur est de la version {found}, et le plugin en est à la version {current} :"
			" regénérez-le, puis remplacez-le sur le serveur web."
		),
		"PHP implant to generate again: {destinations}": "implant PHP à regénérer : {destinations}",
		"Where to write the PHP implant": "Où écrire l'implant PHP",
		"Implant generated: {name}. The address ends with this name, that of the script on the web server:"
		" https://…/{name}": (
			"Implant généré : {name}. L'adresse finit par ce nom, celui du script sur le serveur web : https://…/{name}"
		),
		"Copy the name of the script": "Copier le nom du script",
		"“{name}” copied: paste it at the end of the address.": "« {name} » copié : le coller à la fin de l'adresse.",
		"The address must end with the name of the script: {name}": (
			"L'adresse doit finir par le nom du script : {name}"
		),
		"The PHP implant cannot be written: {error}": "L'implant PHP ne peut être écrit : {error}",
		"PHP implant written: {path}. Place it on the web server, in the directory where the files go, then give"
		" its address here, and save.": (
			"Implant PHP écrit : {path}. Le placer sur le serveur web, dans le répertoire où vont les fichiers, puis"
			" donner son adresse ici, et enregistrer."
		),
	},
}


def t(text: str) -> str:
	return TRANSLATIONS.get(i18n.current(), {}).get(text, text)
