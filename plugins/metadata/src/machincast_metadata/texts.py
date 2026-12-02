"""Les textes des métadonnées, en anglais, et leur traduction, dans la langue de MachinCast
(https://github.com/dascritch/machincast/issues/649). Le catalogue de MachinCast ne relève que son propre code : le
plugin garde le sien."""

from machincast import i18n

TRANSLATIONS: dict[str, dict[str, str]] = {
	"fr": {
		"Metadata": "Métadonnées",
		"Link": "Lien",
		"Text": "Texte",
		"Image": "Image",
		"E-mail address": "Adresse e-mail",
		"Internal name": "Nom interne",
		"Type": "Type",
		"Value of the station if missing": "Valeur de la radio si manquante",
		"Value of the station": "Valeur de la radio",
		"Directory of the documents": "Répertoire des documents",
		"Choose…": "Choisir…",
		"Choose the image…": "Choisir l'image…",
		"Add a field": "Ajouter un champ",
		"Remove the field": "Retirer le champ",
		"Save": "Enregistrer",
		"Saved.": "Enregistré.",
		"Images": "Images",
		"Value of the station: {value}": "Valeur de la radio : {value}",
		"The fields of the metadata of the shows, each with the value of the station, and the directory where the"
		" images are copied.": (
			"Les champs des métadonnées des émissions, chacun avec la valeur de la radio, et le répertoire où les images"
			" sont copiées."
		),
		"Field “{name}”: an internal name has only lower-case letters without accent, digits and _, and starts with a"
		" letter.": (
			"Champ « {name} » : un nom interne n'a que des lettres minuscules sans accent, des chiffres et _, et commence"
			" par une lettre."
		),
		"Two fields are called “{name}”.": "Deux champs s'appellent « {name} ».",
		"“{value}” is not a link: it starts with http:// or https://.": (
			"« {value} » n'est pas un lien : il commence par http:// ou https://."
		),
		"“{value}” is not an e-mail address.": "« {value} » n'est pas une adresse e-mail.",
		"Choose the directory of the documents in the window of the metadata plugin, before an image.": (
			"Choisissez le répertoire des documents dans la fenêtre du plugin des métadonnées, avant une image."
		),
		"The image {path} cannot be copied: {error}": "L'image {path} ne peut pas être copiée : {error}",
		"metadata: unreadable: {error}": "métadonnées : illisibles : {error}",
		"Without database: {error}": "Sans base : {error}",
		"Images ({patterns})": "Images ({patterns})",
	}
}


def t(text: str) -> str:
	"""Le texte dans la langue de MachinCast, sinon en anglais."""
	return TRANSLATIONS.get(i18n.current(), {}).get(text, text)
