"""Les textes du plugin « push », en anglais, et leur traduction, dans la langue de MachinCast
(https://github.com/dascritch/machincast/issues/123). Le catalogue de MachinCast ne relève que son propre code : le
plugin garde le sien."""

from machincast import i18n

TRANSLATIONS: dict[str, dict[str, str]] = {
	"fr": {
		"line {line}: {reason}": "ligne {line} : {reason}",
		"push: the channel “{name}” failed": "push : le canal « {name} » a échoué",
		"push: the antenna could not be read": "push : l'antenne n'a pu être lue",
		"At each change of event or title, Machin player renders the template of each enabled channel and sends"
		" the document, unless it is the same as the last one. The secrets are encrypted in the database.": (
			"À chaque changement d'événement ou de titre, Machin player rend le template de chaque canal actif et"
			" envoie le document, sauf s'il est le même que le dernier. Les secrets sont chiffrés en base."
		),
		"New channel…": "Nouveau canal…",
		"New channel": "Nouveau canal",
		"Name of the channel (letters, digits, _ and -):": "Nom du canal (lettres, chiffres, _ et -) :",
		"“{name}” is not a free channel name": "« {name} » n'est pas un nom de canal libre",
		"Delete": "Supprimer",
		"Test the file": "Tester le fichier",
		"Test the sending": "Tester l'envoi",
		"Send again": "Refaire l'envoi",
		"Save": "Enregistrer",
		"Preview": "Aperçu",
		"Enabled: Machin player sends at each change": "Actif : Machin player envoie à chaque changement",
		"None": "Aucune",
		"Username and password": "Identifiant et mot de passe",
		"Token": "Jeton",
		"Free headers": "En-têtes libres",
		"One header per line: Name: value": "Un en-tête par ligne : Nom: valeur",
		"Edit in an external editor": "Éditer dans un éditeur externe",
		"Address": "Adresse",
		"Method": "Méthode",
		"Content type": "Type de contenu",
		"Encoding": "Encodage",
		"Authentication": "Authentification",
		"Username": "Identifiant",
		"Password": "Mot de passe",
		"Headers": "En-têtes",
		"Attempts": "Tentatives",
		"Wait between attempts": "Attente entre les tentatives",
		"Template": "Template",
		"saved, leave empty to keep it": "enregistré, laisser vide pour le garder",
		"The channels cannot be read: {error}": "Les canaux ne peuvent être lus : {error}",
		"The channel cannot be saved: {error}": "Le canal ne peut être enregistré : {error}",
		"Saved. Machin player takes it at its next sending.": (
			"Enregistré. Machin player le prend à son prochain envoi."
		),
		"The channel cannot be deleted: {error}": "Le canal ne peut être supprimé : {error}",
		"The antenna cannot be read: {error}": "L'antenne ne peut être lue : {error}",
		"Sending…": "Envoi…",
		"Not sent: {reason}": "Non envoyé : {reason}",
		"Sending mode": "Mode d'envoi",
		"PHP implant": "Implant PHP",
		"Deposited file": "Fichier déposé",
		"Generate the PHP implant…": "Générer l'implant PHP…",
		"Where to write the PHP implant": "Où écrire l'implant PHP",
		"Implant generated: {name}. Its address is that of this script on the web server.": (
			"Implant généré : {name}. Son adresse est celle de ce script sur le serveur web."
		),
		"The deposited file is 4 to 16 letters, digits or _, and the extension xml, json, html, svg, csv,"
		" jpg or ics: {name}": (
			"Le fichier déposé a 4 à 16 lettres, chiffres ou _, et l'extension xml, json, html, svg, csv, jpg ou ics :"
			" {name}"
		),
		"The PHP implant cannot be written: {error}": "L'implant PHP ne peut être écrit : {error}",
		"PHP implant written: {path}. Place it on the web server, in the directory where the files go, then give"
		" its address here, and save.": (
			"Implant PHP écrit : {path}. Le placer sur le serveur web, dans le répertoire où vont les fichiers, puis"
			" donner son adresse ici, et enregistrer."
		),
		"Sent: {reason}": "Envoyé : {reason}",
	},
}


def t(text: str) -> str:
	return TRANSLATIONS.get(i18n.current(), {}).get(text, text)
