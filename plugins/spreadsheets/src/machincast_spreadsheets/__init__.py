"""Les exports de Machin interface en tableurs LibreOffice (.ods) et Excel (.xlsx)
(https://github.com/dascritch/machincast/issues/391).

Le plugin répond au point « interface.table_formats », une fois par format : « Exporter ce tableau… », l'historique de
diffusion et la simulation proposent ses deux formats après le CSV. Il écrit les deux avec la seule bibliothèque standard
de Python : l'activer n'installe rien.
"""

from machincast.plugins import Plugin
from machincast.plugins.tables import POINT, TableFormat
from machincast_spreadsheets import ods, xlsx
from machincast_spreadsheets.texts import t


def register(plugin: Plugin) -> None:
	plugin.on(POINT, lambda _data: TableFormat(t("LibreOffice spreadsheet"), ".ods", ods.write))
	plugin.on(POINT, lambda _data: TableFormat(t("Excel spreadsheet"), ".xlsx", xlsx.write))
