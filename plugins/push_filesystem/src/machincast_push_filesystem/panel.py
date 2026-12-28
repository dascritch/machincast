"""Les champs du répertoire dans l'onglet « Destinations » de « push » (https://github.com/dascritch/machincast/issues/681)."""

from machincast_push.api_panel import Editor, Field, FormPanel
from PySide6.QtWidgets import QFileDialog, QLineEdit, QPushButton

from machincast_push_filesystem.texts import t
from machincast_push_filesystem.transport import DIRECTORY, NETWORK, FileSystem


class DirectoryPanel(FormPanel):
	def __init__(self, editor: Editor) -> None:
		fields = (
			Field(DIRECTORY, t("Directory"), hint=t("empty: a trial, in /tmp")),
			Field(NETWORK, t("Only if a network share is mounted there"), default=False),
		)
		note = t(
			"The broadcast service writes there, with its own account: it needs the right to. Without a directory,"
			" nothing is published: the documents are written in /tmp/machincast-push-…, to look at them."
		)
		super().__init__(editor, FileSystem.name, fields, note=note)
		choose = QPushButton(t("Choose the directory…"), editor.widget())
		choose.setObjectName("choose_directory")
		choose.clicked.connect(self._choose)
		self.rows.insert(1, ("", choose))

	def _choose(self) -> None:
		_field, line = self.open_fields[DIRECTORY]
		assert isinstance(line, QLineEdit)
		found = QFileDialog.getExistingDirectory(self.editor.widget(), t("Where to publish the documents"), line.text())
		if found != "":
			line.setText(found)
