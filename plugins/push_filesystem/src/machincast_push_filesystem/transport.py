"""Le mode d'envoi « local » du plugin « push » (https://github.com/dascritch/machincast/issues/681) : dans un répertoire du
poste, ou, sans répertoire choisi, dans un répertoire de /tmp, pour regarder les documents."""

import errno
import getpass
import tempfile
from collections.abc import Sequence
from pathlib import Path
from typing import TYPE_CHECKING

from machincast_push.api import Destination, Outcome, Rendered, Transport, plain_name

from machincast.protection import is_sound_file
from machincast_push_filesystem.shelf import Shelf
from machincast_push_filesystem.texts import t

if TYPE_CHECKING:
	from machincast_push.api_panel import Editor, Panel

DIRECTORY, NETWORK = "directory", "network"
"""Les réglages : le répertoire, et s'il doit être sur un partage réseau monté."""


def trial_directory(name: str) -> Path:
	"""Le répertoire d'essai de la destination de cette clé : /tmp/machincast-push-<compte>/<destination>."""
	return Path(tempfile.gettempdir()) / f"machincast-push-{getpass.getuser()}" / name


class FileSystem(Transport):
	name = "local"
	"""Le nom d'avant ce plugin : une destination « test local » enregistrée reste valable."""

	def __init__(self, shelf: Shelf) -> None:
		self.shelf = shelf

	def label(self) -> str:
		return t("Directory of the computer")

	def attempt(self, destination: Destination, documents: Sequence[Rendered]) -> Outcome:
		files = {}
		for document in documents:
			if not plain_name(document.filename):
				return Outcome(success=False, reason=t("invalid file name: {name}").format(name=document.filename))
			files[document.filename] = document.content
		chosen = destination.option(DIRECTORY, "")
		directory = Path(chosen)
		if chosen == "":
			directory = trial_directory(destination.name)
		try:
			reason = self._written(destination, directory, files)
		except OSError as error:
			return Outcome(success=False, reason=_explained(error, directory))
		if reason != "":
			return Outcome(success=False, reason=reason)
		return Outcome(success=True, reason=t("written in {directory}").format(directory=directory))

	def _written(self, destination: Destination, directory: Path, files: dict[str, bytes]) -> str:
		"""Écrit les fichiers ; rend pourquoi ils ne le sont pas, ou rien."""
		if destination.option(DIRECTORY, "") == "":
			self.shelf.try_out(directory, files)
			return ""
		if not directory.is_absolute():
			return t("not an absolute path: {directory}").format(directory=directory)
		if (destination.option(NETWORK, default=False)) and (not self.shelf.on_network(directory)):
			return t("{directory}: the network share is not mounted, nothing is written").format(directory=directory)
		self.shelf.publish(directory, files)
		return ""

	def panel(self, editor: "Editor") -> "Panel":
		from machincast_push_filesystem.panel import DirectoryPanel

		return DirectoryPanel(editor)

	def refusal(self, destination: Destination, filename: str) -> str:
		if is_sound_file(Path(filename)):
			return t("MachinCast never writes a sound file: {name}").format(name=filename)
		return ""


def _explained(error: OSError, directory: Path) -> str:
	"""Un refus dit quel compte n'a pas le droit : celui du service, et non le sien."""
	if (isinstance(error, NotADirectoryError)) or (error.errno == errno.ENOENT):
		return t("{directory}: directory not found; MachinCast does not create it").format(directory=directory)
	if error.errno in (errno.EACCES, errno.EPERM, errno.EROFS):
		return t("{directory}: the account “{account}” cannot write in it").format(
			directory=directory, account=getpass.getuser()
		)
	return str(error)
