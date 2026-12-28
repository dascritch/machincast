"""Le test local (https://github.com/dascritch/machincast/issues/123) : les documents s'écrivent dans un répertoire de
/tmp, pour les regarder ; rien n'est envoyé."""

import getpass
import os
import tempfile
from collections.abc import Sequence
from pathlib import Path
from typing import TYPE_CHECKING

from machincast_push.model import Destination, plain_name
from machincast_push.rendering import Rendered
from machincast_push.texts import t
from machincast_push.transport import Outcome, Transport

if TYPE_CHECKING:
	from machincast_push.panel import Editor, Panel

LOCAL_ROOT = Path(tempfile.gettempdir())
"""Où le test local écrit : un répertoire par compte, machincast-push-<compte>, puis un par destination."""


def local_directory(name: str) -> Path:
	"""Le répertoire du test local de la destination de cette clé : /tmp/machincast-push-<compte>/<destination>. Un
	répertoire par compte : le service de diffusion et l'interface, sous deux comptes, n'écrivent pas l'un chez l'autre."""
	return LOCAL_ROOT / f"machincast-push-{getpass.getuser()}" / name


class Local(Transport):
	name = "local"

	def label(self) -> str:
		return t("Local test")

	def attempt(self, destination: Destination, documents: Sequence[Rendered]) -> Outcome:
		"""Chaque document écrit dans le répertoire de la destination, d'un coup, par un renommage. Ce sont des fichiers
		temporaires, hors de la liste des fichiers de MachinCast."""
		directory = local_directory(destination.name)
		for document in documents:
			if not plain_name(document.filename):
				return Outcome(success=False, reason=f"invalid file name: {document.filename}")
		try:
			directory.mkdir(parents=True, exist_ok=True)
			for document in documents:
				temporary = directory / f".{document.filename}.tmp"
				temporary.write_bytes(document.content)
				os.replace(temporary, directory / document.filename)  # fichier de MachinCast : test local, dans /tmp
		except OSError as error:
			return Outcome(success=False, reason=str(error))
		return Outcome(success=True, reason=f"written in {directory}")

	def panel(self, editor: "Editor") -> "Panel":
		from machincast_push.panel import NotePanel

		def note() -> str:
			return t("Nothing is sent: the documents are written in {directory}, to look at them.").format(
				directory=local_directory((editor.current_name()) or ("…"))
			)

		return NotePanel(editor, "local_note", note)
