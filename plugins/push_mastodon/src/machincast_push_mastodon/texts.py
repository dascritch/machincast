"""Les textes du plugin « push_mastodon », en anglais, et leur traduction, dans la langue de MachinCast."""

from machincast import i18n

TRANSLATIONS: dict[str, dict[str, str]] = {
	"fr": {
		"account @{name}, on {server}": "compte @{name}, sur {server}",
		"Public": "Publique",
		"Quiet public, out of the timelines": "Publique discrète, hors des fils",
		"Followers only": "Abonnés seulement",
		"Access token": "Jeton d'accès",
		"Visibility": "Visibilité",
		"The address is that of the server of the account. The token is created there, Preferences, Development, New"
		" application, with the scopes write:statuses, write:media and read:accounts.": (
			"L'adresse est celle du serveur du compte. Le jeton s'y crée, Préférences, Développement, Nouvelle"
			" application, avec les droits write:statuses, write:media et read:accounts."
		),
	},
}


def t(text: str) -> str:
	return TRANSLATIONS.get(i18n.current(), {}).get(text, text)
