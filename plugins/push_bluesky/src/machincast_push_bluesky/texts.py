"""Les textes du plugin « push_bluesky », en anglais, et leur traduction, dans la langue de MachinCast."""

from machincast import i18n

TRANSLATIONS: dict[str, dict[str, str]] = {
	"fr": {
		"account @{handle}": "compte @{handle}",
		"{name} is too heavy for Bluesky: 2 MB at most": "{name} est trop lourde pour Bluesky : 2 Mo au plus",
		"Account": "Compte",
		"App password": "Mot de passe d'application",
		"Each message is public. The app password is created in Bluesky, Settings, Privacy and security: never give"
		" the password of the account.": (
			"Chaque message est public. Le mot de passe d'application se crée dans Bluesky, Paramètres, Confidentialité"
			" et sécurité : ne jamais donner le mot de passe du compte."
		),
	},
}


def t(text: str) -> str:
	return TRANSLATIONS.get(i18n.current(), {}).get(text, text)
