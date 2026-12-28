"""Les textes du plugin « push_s3 », en anglais, et leur traduction, dans la langue de MachinCast."""

from machincast import i18n

TRANSLATIONS: dict[str, dict[str, str]] = {
	"fr": {
		"S3 storage": "Stockage S3",
		"not the address of a storage, {example}: {url}": "pas l'adresse d'un stockage, {example} : {url}",
		"placed in {url}": "déposé dans {url}",
		"Region": "Région",
		"Access key": "Clé d'accès",
		"Secret key": "Clé secrète",
		"Readable by everyone": "Lisible par tous",
	},
}


def t(text: str) -> str:
	return TRANSLATIONS.get(i18n.current(), {}).get(text, text)
