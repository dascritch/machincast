"""Les textes du plugin « push_samba », en anglais, et leur traduction, dans la langue de MachinCast."""

from machincast import i18n

TRANSLATIONS: dict[str, dict[str, str]] = {
	"fr": {
		"Windows or Samba share": "Partage Windows ou Samba",
		"not the address of a share, {example}: {url}": "pas l'adresse d'un partage, {example} : {url}",
		"placed in {path}": "déposé dans {path}",
		"the server refuses the account “{account}”: check its password": (
			"le serveur refuse le compte « {account} » : vérifier son mot de passe"
		),
		"share or directory not found: {path}": "partage ou répertoire introuvable : {path}",
		"the account “{account}” cannot write in {path}": "le compte « {account} » ne peut pas écrire dans {path}",
		"Username": "Identifiant",
		"Password": "Mot de passe",
		"Domain": "Domaine",
		"empty without a Windows domain": "vide sans domaine Windows",
	},
}


def t(text: str) -> str:
	return TRANSLATIONS.get(i18n.current(), {}).get(text, text)
