"""Les formats de fichier d'un export de tableau (https://github.com/dascritch/machincast/issues/391) : le CSV, puis ceux
que les plugins ajoutent, par le point « interface.table_formats ».

TableFormats, enfant de la fenêtre principale, interroge les plugins. Un tableau le trouve en remontant ses parents
(offered), dans un onglet comme dans une fenêtre ouverte par-dessus : aucun écran n'a à le recevoir.
"""

import logging
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import QObject, Qt
from PySide6.QtWidgets import QWidget

from machincast import created_files
from machincast.i18n import _
from machincast.interface.plugin_questions import AskPlugins
from machincast.plugins.points import FAILURES
from machincast.plugins.tables import POINT, Table, TableFormat
from machincast.protection import check_writing

log = logging.getLogger(__name__)

CSV = TableFormat(_("CSV spreadsheet"), ".csv", lambda table: table.in_csv().encode("utf-8-sig"))
"""En UTF-8, avec BOM pour les tableurs."""


class TableFormats(QObject):
	"""Les formats des plugins, demandés à chaque export."""

	def __init__(self, ask_plugins: AskPlugins, parent: QWidget) -> None:
		super().__init__(parent)
		self.ask_plugins = ask_plugins

	def offered(self) -> dict[str, TableFormat]:
		"""Par leur filtre du sélecteur de fichier ; une réponse d'un autre type est consignée, et laissée."""
		found = {}
		for plugin, answer in self.ask_plugins(POINT, {}):
			if isinstance(answer, TableFormat):
				found[answer.filter] = replace(answer, write=_guarded(plugin, answer))
			else:
				log.warning(_("plugin “{plugin}”: a table format is expected").format(plugin=plugin))
		return found


def _guarded(plugin: str, format_: TableFormat) -> Callable[[Table], bytes]:
	"""L'écriture d'un plugin : son échec est celui de l'export, que l'écran annonce."""

	def write(table: Table) -> bytes:
		try:
			return format_.write(table)
		except FAILURES as error:
			log.error(_("plugin “{plugin}”: {error}").format(plugin=plugin, error=error), exc_info=error)
			raise OSError(str(error)) from error

	return write


def offered(widget: QWidget) -> dict[str, TableFormat]:
	"""Les formats des plugins, pour un export de cet écran ; aucun hors de la fenêtre principale."""
	above: QWidget | None = widget
	while above is not None:
		formats = above.findChild(TableFormats, options=Qt.FindChildOption.FindDirectChildrenOnly)
		if isinstance(formats, TableFormats):
			return formats.offered()
		above = above.parentWidget()
	return {}


def with_extension(path: Path, extension: str) -> Path:
	"""Le chemin, avec l'extension du format exporté s'il ne l'a pas déjà : « grille » devient « grid.pls »,
	« matinale.flac » devient « matinale.flac.csv »."""
	if path.suffix.lower() == extension:
		return path
	return path.with_name(f"{path.name}{extension}")


def save(path: Path, content: bytes) -> None:
	"""Un export n'écrit jamais un fichier sonore, ni un fichier que MachinCast n'a pas créé."""
	check_writing(path)
	created_files.write_bytes(path, content)
