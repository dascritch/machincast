"""Les champs de l'implant PHP dans l'onglet « Destinations » de « push » (https://github.com/dascritch/machincast/issues/665).

« Générer l'implant PHP… » crée une nouvelle paire de clés et un nouveau jeton, enregistrés avec la destination, et écrit
le script là où on le demande. Un implant généré plus ancien que celui du plugin
(https://github.com/dascritch/machincast/issues/781) : la note le dit, avec ce qu'apportent les versions venues depuis, et
le bouton devient « Regénérer l'implant PHP… ».
"""

from pathlib import Path
from typing import Any

from machincast_push.model import Destination
from machincast_push.panel import Editor, Panel
from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QFileDialog, QLabel, QPushButton, QWidget

from machincast import created_files
from machincast.shared import parameters
from machincast_php_implant import implant
from machincast_php_implant.texts import t
from machincast_php_implant.transport import IMPLANT_TOKEN, PRIVATE_KEY, Generated, generated


def note_text(found: Generated) -> str:
	"""Le nom du script et son adresse ; d'un implant ancien, pourquoi le remplacer."""
	lines = [
		t(
			"Implant generated: {name}. The address ends with this name, that of the script on the web server:"
			" https://…/{name}"
		).format(name=found.name)
	]
	if found.outdated():
		lines.append(
			t(
				"This implant is version {found}, and the plugin is at version {current}: generate it again, then replace"
				" it on the web server."
			).format(found=found.version, current=implant.VERSION)
		)
	for version, change in implant.changes_since(found.version):
		lines.append(t("Version {version}: {change}").format(version=version, change=t(change)))
	return "\n".join(lines)


class ImplantPanel(Panel):
	addressed = True

	def __init__(self, editor: Editor) -> None:
		super().__init__(editor)
		self.pending: implant.Implant | None = None
		"""L'implant tout juste généré, jusqu'à son enregistrement avec la destination."""
		self.found = generated(Destination(name=""))
		self.button = QPushButton(t("Generate the PHP implant…"), editor.widget())
		self.button.setObjectName("generate_implant")
		self.button.clicked.connect(self._ask_directory)
		self.note = QLabel(editor.widget())
		self.note.setObjectName("implant_note")
		self.note.setWordWrap(True)
		# Le nom du script se sélectionne, et se copie d'un clic, pour le coller à la fin de l'adresse.
		self.note.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
		self.copy = QPushButton(t("Copy the name of the script"), editor.widget())
		self.copy.setObjectName("copy_implant")
		self.copy.clicked.connect(self._copy_name)
		self.rows = [("", self.button), ("", self.note), ("", self.copy)]

	def shows(self, field: QWidget) -> bool:
		return (field is self.button) or (self.found.name != "")

	def fill(self, destination: Destination) -> None:
		self.pending = None
		self.found = generated(destination)
		self.note.setText(note_text(self.found))
		self.button.setEnabled(self.editor.current_name() != "")
		self.button.setText(t("Generate the PHP implant…"))
		if self.found.outdated():
			self.button.setText(t("Generate the PHP implant again…"))

	def settings(self) -> dict[str, Any]:
		if self.pending is None:
			return {}
		return Generated(self.pending.name, self.pending.public_key, implant.VERSION).public()

	def secrets(self, stored: Destination) -> dict[str, Any]:
		if self.pending is None:
			return {}
		return {PRIVATE_KEY: self.pending.private_key, IMPLANT_TOKEN: self.pending.token}

	def _copy_name(self) -> None:
		QGuiApplication.clipboard().setText(self.found.name)
		self.editor.shared.tell(t("“{name}” copied: paste it at the end of the address.").format(name=self.found.name))

	def _ask_directory(self) -> None:
		directory = QFileDialog.getExistingDirectory(self.editor.widget(), t("Where to write the PHP implant"))
		if directory != "":
			self.generate(Path(directory))

	def generate(self, directory: Path) -> Path | None:
		"""Génère l'implant PHP de la destination : une nouvelle paire de clés et un nouveau jeton, enregistrés chiffrés
		avec elle, puis son script, écrit dans ce répertoire. Un implant déjà posé ne la reconnaît plus."""
		shared = self.editor.shared
		if shared.current_key() is None:
			error = parameters.MissingSecretKey()
			shared.notify(t("The PHP implant cannot be generated: {error}").format(error=error), failure=True)
			return None
		created = self.pending = implant.new_implant()
		if not self.editor.save():
			return None
		path = directory / created.name
		try:
			created_files.write_text(path, implant.script(created))
		except OSError as error:
			shared.notify(t("The PHP implant cannot be written: {error}").format(error=error), failure=True)
			return None
		shared.notify(
			t(
				"PHP implant written: {path}. Place it on the web server, in the directory where the files go, then give"
				" its address here, and save."
			).format(path=path),
			failure=False,
		)
		return path
