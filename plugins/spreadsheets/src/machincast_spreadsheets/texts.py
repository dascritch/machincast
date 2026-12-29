"""Les textes du plugin, en anglais, et leur traduction, dans la langue de MachinCast
(https://github.com/dascritch/machincast/issues/391). Le catalogue de MachinCast ne relève que son propre code : le
plugin garde le sien."""

from machincast import i18n

TRANSLATIONS: dict[str, dict[str, str]] = {
	"fr": {
		"LibreOffice spreadsheet": "Tableur LibreOffice",
		"Excel spreadsheet": "Tableur Excel",
	},
}


def t(text: str) -> str:
	return TRANSLATIONS.get(i18n.current(), {}).get(text, text)
