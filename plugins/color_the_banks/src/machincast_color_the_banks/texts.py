"""Les textes du plugin « color_the_banks », en anglais, et leur traduction, dans la langue de MachinCast."""

from machincast import i18n

TRANSLATIONS: dict[str, dict[str, str]] = {
	"fr": {
		"Co&lour": "Cou&leur",
		"Colour of the bank": "Couleur de la banque",
		"Choose…": "Choisir…",
		"Remove the colour": "Retirer la couleur",
		"The colour of the bank in the tables": "La couleur de la banque dans les tableaux",
		"The colour of a bank is chosen in its card. The tables show it in the cells of the bank.": (
			"La couleur d'une banque se choisit dans sa fiche. Les tableaux la montrent dans les cellules de la banque."
		),
		"Colour the timeline of the On-air tab too": "Colorer aussi la frise de l'onglet Antenne",
		"If the plugin “Spectrum wave” is enabled, the timeline keeps its colours.": (
			"Si le plugin « Spectre coloré » est activé, la frise garde ses couleurs."
		),
		"The colours cannot be read: {error}": "Les couleurs ne peuvent être lues : {error}",
		"The colour of the timeline cannot be saved: {error}": "La couleur de la frise ne peut être enregistrée : {error}",
		"color_the_banks: colours unreadable: {error}": "color_the_banks : couleurs illisibles : {error}",
	},
}


def t(text: str) -> str:
	return TRANSLATIONS.get(i18n.current(), {}).get(text, text)
