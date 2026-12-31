"""Les textes des étiquettes, en anglais, et leur traduction, dans la langue de MachinCast
(https://github.com/dascritch/machincast/issues/1096). Le catalogue de MachinCast ne relève que son propre code : le
plugin garde le sien."""

from machincast import i18n

TRANSLATIONS: dict[str, dict[str, str]] = {
	"fr": {
		"Tags": "Étiquettes",
		"{kind}: {name}": "{kind} : {name}",
		"Remove the tag “{tag}”": "Retirer l'étiquette « {tag} »",
		"Add a tag…": "Ajouter une étiquette…",
		"Add a tag": "Ajouter une étiquette",
		"New tag, of type": "Nouvelle étiquette, de type",
		"Type of the new tag": "Type de la nouvelle étiquette",
		"Choose or type…": "Choisir ou écrire…",
		"Create “{name}”": "Créer « {name} »",
		"The tag “{name}” is not added: Enter adds it, or clear it.": (
			"L'étiquette « {name} » n'est pas ajoutée : Entrée l'ajoute, ou effacez-la."
		),
	},
}


def t(text: str) -> str:
	return TRANSLATIONS.get(i18n.current(), {}).get(text, text)
