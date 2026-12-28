"""Les textes du plugin « push_signal », en anglais, et leur traduction, dans la langue de MachinCast."""

from machincast import i18n

TRANSLATIONS: dict[str, dict[str, str]] = {
	"fr": {
		"no recipient": "aucun destinataire",
		"nothing to send, the documents are empty": "rien à envoyer, les documents sont vides",
		"sent to {count} recipient(s)": "parti à {count} destinataire(s)",
		"Number that sends": "Numéro qui envoie",
		"Recipients": "Destinataires",
		"numbers or groups, separated by commas": "des numéros ou des groupes, séparés de virgules",
		"The messages go through a gateway, signal-cli-rest-api, that the administrator installs; the address is its"
		" own.": (
			"Les messages passent par une passerelle, signal-cli-rest-api, que l'administrateur installe ; l'adresse est"
			" la sienne."
		),
	},
}


def t(text: str) -> str:
	return TRANSLATIONS.get(i18n.current(), {}).get(text, text)
