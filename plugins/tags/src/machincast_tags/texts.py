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
		"Remove a tag": "Retirer une étiquette",
		"no tag": "aucune étiquette",
		"To {count} sound": "À {count} sonore",
		"To {count} sounds": "À {count} sonores",
		"Add no tag": "Ne pas ajouter d'étiquette",
		"Remove “{tag}” from {count} sounds?": "Retirer « {tag} » de {count} sonores ?",
		"Keep the tag": "Garder l'étiquette",
		"Tags: {error}": "Étiquettes : {error}",
		"“{tag}”: no sound changed, all had it already": "« {tag} » : aucun sonore changé, tous l'avaient déjà",
		"“{tag}” added to {count} sound": "« {tag} » ajoutée à {count} sonore",
		"“{tag}” added to {count} sounds": "« {tag} » ajoutée à {count} sonores",
		"; one had it already": " ; un seul l'avait déjà",
		"; {count} had it already": " ; {count} l'avaient déjà",
		"“{tag}” removed from {count} sound": "« {tag} » retirée de {count} sonore",
		"“{tag}” removed from {count} sounds": "« {tag} » retirée de {count} sonores",
		"The tag “{name}” is not added: Enter adds it, or clear it.": (
			"L'étiquette « {name} » n'est pas ajoutée : Entrée l'ajoute, ou effacez-la."
		),
	},
}


def t(text: str) -> str:
	return TRANSLATIONS.get(i18n.current(), {}).get(text, text)


def counted(singular: str, plural: str, count: int, **fields: str) -> str:
	"""Le texte au singulier ou au pluriel, traduit, son champ {count} rempli."""
	return t({True: singular, False: plural}[count == 1]).format(count=count, **fields)
