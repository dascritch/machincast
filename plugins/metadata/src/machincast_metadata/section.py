"""L'encadré « Métadonnées » de la fiche d'un événement, dans Machin interface
(https://github.com/dascritch/machincast/issues/649), par le point « interface.event_card »
(https://github.com/dascritch/machincast/issues/611).

Une ligne par champ réglé dans la fenêtre du plugin : un lien, un texte ou une adresse e-mail se saisit ; une image se
choisit, et se copie à l'enregistrement dans le répertoire des documents. Un champ qui prend la valeur de la radio la
montre, grisée, tant que l'émission n'a pas la sienne. Dans la fiche, l'encadré est une ligne du formulaire, sous
« Secours d'un stream tombé », pour les émissions et les spéciaux seulement : la section elle-même, cachée, ne décale
pas la liste de lecture. Les valeurs s'enregistrent avec l'événement, dans sa colonne properties, sous la clé du
plugin ; sans valeur, la clé en part.
"""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PySide6.QtWidgets import QFileDialog, QFormLayout, QGroupBox, QHBoxLayout, QLineEdit, QPushButton, QWidget

from machincast.created_files import NotCreatedByMachinCast
from machincast.interface.card import CardSection, Refusal
from machincast.interface.event_card import BREAKING, PRIORITIES, EventCard
from machincast.protection import ProtectedSoundFile
from machincast_metadata import documents, queries
from machincast_metadata.catalogue import texts
from machincast_metadata.fields import IMAGE, Field, read_directory, read_fields, refusal
from machincast_metadata.texts import t

WITH_METADATA = ("show", "special")
"""Les priorités qui ont des métadonnées : celles que publient le push et les calendriers."""


def choose_image(parent: QWidget) -> Path | None:
	"""Une image choisie dans le sélecteur du poste ; None si le choix est abandonné."""
	pattern_list = []
	for extension in documents.IMAGE_EXTENSIONS:
		pattern_list.append(f"*{extension}")
	patterns = " ".join(pattern_list)
	path, _filter = QFileDialog.getOpenFileName(
		parent, t("Image"), "", t("Images ({patterns})").format(patterns=patterns)
	)
	if path == "":
		return None
	return Path(path)


def field_row(form: QFormLayout, widget: QWidget) -> int:
	"""La ligne du formulaire dont ce widget est le champ."""
	for row in range(form.rowCount()):
		item = form.itemAt(row, QFormLayout.ItemRole.FieldRole)
		if (item is not None) and (item.widget() is widget):
			return row
	raise LookupError(widget.objectName())


@dataclass
class Row:
	field: Field
	editor: QLineEdit
	previous: str = ""
	"""La valeur lue en base."""
	chosen: Path | None = None
	"""Pour une image, celle choisie, à copier à l'enregistrement."""


class MetadataSection(CardSection):
	def __init__(
		self,
		connection: queries.Connection,
		parent: QWidget | None = None,
		written: Callable[[], Any] | None = None,
		card: EventCard | None = None,
	) -> None:
		"""written est appelé après l'écriture des valeurs : le catalogue relit la base à la prochaine publication.
		card, la fiche qui reçoit l'encadré ; sans elle, la section le garde."""
		super().__init__(parent)
		self.setObjectName("metadata")
		self.connection = connection
		self.written = written
		self._loading = False
		self.rows: list[Row] = []
		self.group = QGroupBox(t("Metadata"), self)
		self.group.setObjectName("metadata_group")
		self.form = QFormLayout(self.group)
		self.card = card
		if card is None:
			form = QFormLayout(self)
			form.setContentsMargins(0, 0, 0, 0)
			form.addRow(self.group)
		else:
			self.hide()
			card_form = card.ui.form
			card_form.insertRow(field_row(card_form, card.ui.stream_fallback) + 1, self.group)
			card.ui.priority.currentIndexChanged.connect(self._follow_priority)

	def _follow_priority(self) -> None:
		"""L'encadré ne se montre que pour une émission ou un spécial, et quand un champ est réglé."""
		shown = self.rows != []
		if self.card is not None:
			index = self.card.ui.priority.currentIndex()
			shown = (shown) and ((*PRIORITIES, BREAKING)[index][0] in WITH_METADATA)
		self.group.setVisible(shown)

	def _changed(self) -> None:
		if not self._loading:
			self.changed.emit()

	def read(self, identifier: int | None) -> None:
		self._loading = True
		while self.form.rowCount() > 0:
			self.form.removeRow(0)
		self.rows = []
		values: dict[str, str] = {}
		if identifier is not None:
			values = texts(queries.values_of(self.connection, identifier))
		for field in read_fields(self.connection):
			self.rows.append(self._row(field, values.get(field.name, "")))
		self._follow_priority()
		self._loading = False

	def _row(self, field: Field, value: str) -> Row:
		editor = QLineEdit(value, self.group)
		editor.setObjectName(f"metadata_{field.name}")
		if (field.inherit) and (field.value != ""):
			editor.setPlaceholderText(t("Value of the station: {value}").format(value=field.value))
		row = Row(field, editor, value)
		if field.kind == IMAGE:
			editor.setReadOnly(True)
			editor.setClearButtonEnabled(True)
			choose = QPushButton(t("Choose the image…"), self.group)
			choose.setObjectName(f"metadata_{field.name}_choose")
			choose.clicked.connect(lambda: self._choose(row))
			line = QHBoxLayout()
			line.addWidget(editor, 1)
			line.addWidget(choose)
			self.form.addRow(field.name, line)
		else:
			self.form.addRow(field.name, editor)
		editor.textChanged.connect(self._changed)
		return row

	def _choose(self, row: Row) -> None:
		chosen = choose_image(self)
		if chosen is None:
			return
		row.chosen = chosen
		row.editor.setText(str(chosen))

	def write(self, identifier: int) -> None:
		"""Vérifie les liens et les adresses, copie les images choisies, puis écrit les valeurs."""
		values: dict[str, str] = {}
		for row in self.rows:
			value = row.editor.text().strip()
			reason = refusal(row.field, value)
			if reason is not None:
				raise Refusal(reason, row.editor)
			if (row.field.kind == IMAGE) and (row.chosen is not None) and (value == str(row.chosen)):
				value = self._copied(row, identifier)
			if value != "":
				values[row.field.name] = value
		queries.write_values(self.connection, identifier, values)
		if self.written is not None:
			self.written()

	def _copied(self, row: Row, identifier: int) -> str:
		"""La copie de l'image choisie, dans le répertoire des documents ; l'ancienne copie de MachinCast part."""
		directory = read_directory(self.connection)
		chosen = row.chosen
		if (directory is None) or (chosen is None):
			raise Refusal(
				t("Choose the directory of the documents in the window of the metadata plugin, before an image.")
			)
		try:
			copy = documents.copy_image(chosen, directory, documents.copy_name(row.field.name, identifier, chosen))
			documents.drop_previous(row.previous, copy, directory)
		except (OSError, NotCreatedByMachinCast, ProtectedSoundFile) as error:
			raise Refusal(t("The image {path} cannot be copied: {error}").format(path=chosen, error=error)) from error
		return str(copy)
