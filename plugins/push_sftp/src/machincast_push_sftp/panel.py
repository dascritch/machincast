"""Les champs du SFTP dans l'onglet « Destinations » de « push » (https://github.com/dascritch/machincast/issues/679).

« Générer une clé SSH » crée une paire : la clé publique se montre, à donner au partenaire, et la clé privée s'enregistre
chiffrée avec la destination, sans jamais se montrer.
"""

from typing import Any

from machincast_push.api import Destination
from machincast_push.api_panel import Editor, Field, FormPanel
from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QLabel, QPushButton, QWidget

from machincast_push_sftp import keys
from machincast_push_sftp.texts import t
from machincast_push_sftp.transport import EXAMPLE, FINGERPRINT, PASSWORD, PRIVATE_KEY, PUBLIC_KEY, USERNAME, Sftp


class SftpPanel(FormPanel):
	def __init__(self, editor: Editor) -> None:
		fields = (
			Field(USERNAME, t("Username")),
			Field(PASSWORD, t("Password"), secret=True, hint=t("empty with an SSH key")),
			Field(FINGERPRINT, t("Fingerprint of the server"), hint="SHA256:…"),
		)
		super().__init__(editor, Sftp.name, fields, address_hint=EXAMPLE)
		self.public_key = ""
		self.private_key = ""
		"""La clé tout juste générée, jusqu'à son enregistrement avec la destination."""
		parent = editor.widget()
		self.button = QPushButton(t("Generate an SSH key"), parent)
		self.button.setObjectName("generate_key")
		self.button.clicked.connect(self.generate)
		self.note = QLabel(parent)
		self.note.setObjectName("public_key")
		self.note.setWordWrap(True)
		self.note.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
		self.copy = QPushButton(t("Copy the public key"), parent)
		self.copy.setObjectName("copy_public_key")
		self.copy.clicked.connect(self._copy)
		self.rows += [("", self.button), ("", self.note), ("", self.copy)]

	def shows(self, field: QWidget) -> bool:
		return (field not in (self.note, self.copy)) or (self.public_key != "")

	def fill(self, destination: Destination) -> None:
		super().fill(destination)
		shown = Destination(destination.name, transport=self.mode, settings=destination.settings)
		self._show_key(shown.option(PUBLIC_KEY, ""))
		self.private_key = ""

	def _show_key(self, public_key: str) -> None:
		self.public_key = public_key
		self.note.setText(
			t("Public key, to give to your partner, for the file authorized_keys of the account:\n{key}").format(
				key=public_key
			)
		)

	def generate(self) -> None:
		pair = keys.new_pair()
		self.private_key = pair.private
		self._show_key(pair.public)
		self.changed.emit()
		self.arranged.emit()
		self.editor.tell(t("New SSH key: save the destination, then give its public key to your partner."))

	def _copy(self) -> None:
		QGuiApplication.clipboard().setText(self.public_key)
		self.editor.tell(t("Public key copied."))

	def settings(self) -> dict[str, Any]:
		found = super().settings()
		found[self.mode][PUBLIC_KEY] = self.public_key
		return found

	def secrets(self, stored: Destination) -> dict[str, Any]:
		found = super().secrets(stored)
		if self.private_key == "":
			return found
		return {self.mode: {**found.get(self.mode, {}), PRIVATE_KEY: self.private_key}}
