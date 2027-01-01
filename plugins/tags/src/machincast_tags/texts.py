"""Les textes des étiquettes, en anglais, et leur traduction, dans la langue de MachinCast
(https://github.com/dascritch/machincast/issues/1096). Le catalogue de MachinCast ne relève que son propre code : le
plugin garde le sien."""

from machincast import i18n
from machincast_tags.tag import Kind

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
		"Only the plugin “{plugin}” changes this type and its tags.": (
			"Seul le plugin « {plugin} » change ce type et ses étiquettes."
		),
		"Tag…": "Étiquette…",
		"Filter by tag": "Filtrer par étiquette",
		"the sounds": "les sonores",
		"Without any tag": "Sans étiquette",
		"The types of tags, and their tags. A double click renames; each change is saved at once.": (
			"Les types d'étiquettes, et leurs étiquettes. Un double-clic renomme ; chaque changement s'enregistre aussitôt."
		),
		"Tag": "Étiquette",
		"Sounds": "Sonores",
		"Only one per sound": "Une seule par sonore",
		"Ticked, a sound carries only one tag of this type: another one replaces it": (
			"Cochée, un sonore ne porte qu'une étiquette de ce type : une autre la remplace"
		),
		"Rename": "Renommer",
		"Delete…": "Supprimer…",
		"A type is deleted once its tags are": "Un type se supprime une fois ses étiquettes supprimées",
		"“{old}” is now called “{new}”": "« {old} » s'appelle maintenant « {new} »",
		"Merge the tags": "Réunir les étiquettes",
		"Keep both tags": "Garder les deux étiquettes",
		"“{into}” already exists in “{kind}”. Merge “{tag}” into it? Its sounds ({count}) will get “{into}”.": (
			"« {into} » existe déjà dans « {kind} ». Y réunir « {tag} » ? Ses sonores ({count}) recevront « {into} »."
		),
		"“{tag}” merged into “{into}”": "« {tag} » réunie à « {into} »",
		"Delete the tag": "Supprimer l'étiquette",
		"Delete “{tag}”? The sounds that carry it ({count}) will lose it.": (
			"Supprimer « {tag} » ? Les sonores qui la portent ({count}) la perdront."
		),
		"“{name}” deleted": "« {name} » supprimé",
		"“{tag}” deleted": "« {tag} » supprimée",
		"Another type is already called “{name}”.": "Un autre type s'appelle déjà « {name} ».",
		"Still several tags of the type “{kind}” on some sounds ({count}): remove some first.": (
			"Encore plusieurs étiquettes du type « {kind} » sur des sonores ({count}) : retirez-en d'abord."
		),
		"A sound now carries only one tag of the type “{kind}”.": (
			"Un sonore ne porte plus qu'une étiquette du type « {kind} »."
		),
		"A sound can now carry several tags of the type “{kind}”.": (
			"Un sonore peut porter plusieurs étiquettes du type « {kind} »."
		),
		"Tag each file read with the genre written in it": "Poser en étiquette le genre écrit dans chaque fichier lu",
		"When it is indexed, or fully audited. The file is never changed; a tag you remove does not come back.": (
			"À son indexation, ou à son audit complet. Le fichier n'est jamais modifié ; une étiquette retirée ne revient pas."
		),
		"The genre of the files does not become a tag.": "Le genre des fichiers ne devient pas une étiquette.",
		"The genre of the files read from now on becomes a tag of the type “{kind}”.": (
			"Le genre des fichiers lus désormais devient une étiquette du type « {kind} »."
		),
		"The tag “{name}” is not added: Enter adds it, or clear it.": (
			"L'étiquette « {name} » n'est pas ajoutée : Entrée l'ajoute, ou effacez-la."
		),
	},
}


def t(text: str) -> str:
	return TRANSLATIONS.get(i18n.current(), {}).get(text, text)


def reserved(kind: Kind) -> str:
	"""Pourquoi ce type et ses étiquettes ne se changent pas ici ; vide s'ils se changent
	(https://github.com/dascritch/machincast/issues/1098)."""
	if kind.owner == "":
		return ""
	return t("Only the plugin “{plugin}” changes this type and its tags.").format(plugin=kind.owner)


def counted(singular: str, plural: str, count: int, **fields: str) -> str:
	"""Le texte au singulier ou au pluriel, traduit, son champ {count} rempli."""
	return t({True: singular, False: plural}[count == 1]).format(count=count, **fields)
