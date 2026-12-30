"""Les champs des métadonnées et le répertoire des documents, réglés dans Machin interface
(https://github.com/dascritch/machincast/issues/649), dans la fenêtre du plugin, menu « Plugins » (point
« interface.plugin_window », https://github.com/dascritch/machincast/issues/587).

Le tableau des champs, chacun avec son nom interne, son type, s'il prend la valeur de la radio quand une émission n'a
pas la sienne, et la valeur de la radio, qui s'écrit, ou, pour une image, se choisit ; puis le répertoire où les images
sont copiées. « Enregistrer » vérifie les noms et les valeurs, copie les images choisies, puis écrit le tout dans une
transaction, au rôle machincast_interface : un champ retiré quitte les événements qui l'avaient.
"""

from collections.abc import Callable
from pathlib import Path
from typing import Any

import psycopg
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
	QAbstractItemView,
	QCheckBox,
	QComboBox,
	QFileDialog,
	QFormLayout,
	QHBoxLayout,
	QLabel,
	QLineEdit,
	QPushButton,
	QTableWidget,
	QTableWidgetItem,
	QVBoxLayout,
	QWidget,
)

from machincast.configuration import Configuration
from machincast.created_files import NotCreatedByMachinCast
from machincast.database import Role, open_connection
from machincast.interface import intents
from machincast.interface.columns import Columns
from machincast.protection import ProtectedSoundFile
from machincast_metadata import documents, queries, section
from machincast_metadata.fields import (
	IMAGE,
	KINDS,
	NAME,
	TEXT,
	Field,
	read_directory,
	read_fields,
	refusal,
	write_directory,
	write_fields,
)
from machincast_metadata.texts import t

NAME_COLUMN = 0
KIND_COLUMN = 1
INHERIT_COLUMN = 2
VALUE_COLUMN = 3
CHOSEN = Qt.ItemDataRole.UserRole
"""Sur la cellule de la valeur d'une image, l'image choisie, à copier à l'enregistrement."""
VIEW = "metadata-fields"
"""Le nom sous lequel les colonnes du tableau sont gardées (machincast.interface.columns)."""

Connect = Callable[[], queries.Connection]


def connector(configuration: Configuration) -> Connect:
	"""La connexion à la base de production, au rôle de l'interface."""

	def connect() -> queries.Connection:
		settings = configuration.database
		return open_connection(settings.socket, settings.production, Role.INTERFACE)

	return connect


def choose_directory(parent: QWidget, departure: str) -> Path | None:
	"""Un répertoire choisi dans le sélecteur du poste ; None si le choix est abandonné."""
	chosen = QFileDialog.getExistingDirectory(parent, t("Directory of the documents"), departure)
	if chosen == "":
		return None
	return Path(chosen)


class Refused(Exception):
	"""Ce qui empêche d'enregistrer les réglages."""


class MetadataSettings(QWidget):
	"""Les champs des métadonnées, et le répertoire des documents."""

	def __init__(
		self,
		configuration: Configuration | None,
		parent: QWidget | None = None,
		connect: Connect | None = None,
		saved: Callable[[], Any] | None = None,
	) -> None:
		super().__init__(parent)
		self.setObjectName("metadata")
		if connect is None:
			assert configuration is not None
			connect = connector(configuration)
		self.open_base = connect
		self.saved = saved
		self.message = QLabel(
			t(
				"The fields of the metadata of the shows, each with the value of the station, and the directory where"
				" the images are copied."
			),
			self,
		)
		self.message.setObjectName("message")
		self.message.setWordWrap(True)
		self.table = QTableWidget(0, 4, self)
		self.table.setObjectName("fields")
		self.table.setHorizontalHeaderLabels(
			[t("Internal name"), t("Type"), t("Value of the station if missing"), t("Value of the station")]
		)
		self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
		self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
		self.table.setAlternatingRowColors(True)
		self.table.verticalHeader().hide()
		self.columns = Columns(self.table, VIEW)
		self.directory = QLineEdit(self)
		self.directory.setObjectName("directory")
		self.directory.setReadOnly(True)
		self.commands: dict[str, QPushButton] = {}
		self._layout()
		self.table.itemSelectionChanged.connect(self._enable)
		self._read()
		# « Enregistrer » n'est disponible qu'une fois un champ changé (https://github.com/dascritch/machincast/issues/959).
		for signal in (self.table.itemChanged, self.directory.textChanged):
			signal.connect(self._modified)

	def _button(self, name: str, text: str, slot: Callable[[], Any]) -> QPushButton:
		button = QPushButton(text, self)
		button.setObjectName(name)
		button.clicked.connect(slot)
		self.commands[name] = button
		return button

	def _layout(self) -> None:
		layout = QVBoxLayout(self)
		layout.addWidget(self.message)
		layout.addWidget(self.table, 1)
		row = QHBoxLayout()
		row.addWidget(self._button("add", intents.label(intents.ADD, t("Add a field")), self._add))
		row.addWidget(self._button("remove", intents.label(intents.REMOVE, t("Remove the field")), self._remove))
		row.addWidget(self._button("choose_image", t("Choose the image…"), self._choose_image))
		row.addStretch()
		layout.addLayout(row)
		form = QFormLayout()
		line = QHBoxLayout()
		line.addWidget(self.directory, 1)
		line.addWidget(self._button("choose_directory", t("Choose…"), self._choose_directory))
		form.addRow(t("Directory of the documents"), line)
		layout.addLayout(form)
		end = QHBoxLayout()
		end.addStretch()
		end.addWidget(self._button("save", t("Save"), self.save))
		layout.addLayout(end)

	# ─── Lecture ───────────────────────────────────────────

	def _read(self) -> None:
		try:
			with self.open_base() as connection, connection.transaction():
				fields = read_fields(connection)
				directory = read_directory(connection)
		except psycopg.Error as error:
			self.message.setText(t("Without database: {error}").format(error=error))
			self._enable()
			self.commands["save"].setEnabled(False)
			return
		self.table.setRowCount(0)
		for field in fields:
			self._append(field)
		if directory is not None:
			self.directory.setText(str(directory))
		self._enable()
		self.commands["save"].setEnabled(False)

	def _modified(self, *_: object) -> None:
		self.commands["save"].setEnabled(True)

	def _append(self, field: Field) -> int:
		row = self.table.rowCount()
		self.table.insertRow(row)
		self.table.setItem(row, NAME_COLUMN, QTableWidgetItem(field.name))
		kind = QComboBox(self.table)
		for value, text in KINDS.items():
			kind.addItem(t(text), value)
		kind.setCurrentIndex(max(kind.findData(field.kind), 0))
		kind.currentIndexChanged.connect(self._enable)
		kind.currentIndexChanged.connect(self._modified)
		self.table.setCellWidget(row, KIND_COLUMN, kind)
		inherit = QCheckBox(self.table)
		inherit.setChecked(field.inherit)
		inherit.toggled.connect(self._modified)
		self.table.setCellWidget(row, INHERIT_COLUMN, inherit)
		self.table.setItem(row, VALUE_COLUMN, QTableWidgetItem(field.value))
		return row

	# ─── Lignes ────────────────────────────────────────────

	def _current(self) -> int | None:
		rows = self.table.selectionModel().selectedRows()
		if rows == []:
			return None
		return rows[0].row()

	def kind_of(self, row: int) -> str:
		chosen = self.table.cellWidget(row, KIND_COLUMN)
		if isinstance(chosen, QComboBox):
			return str(chosen.currentData())
		return TEXT

	def _enable(self) -> None:
		current = self._current()
		self.commands["remove"].setEnabled(current is not None)
		self.commands["choose_image"].setEnabled((current is not None) and (self.kind_of(current) == IMAGE))

	def _add(self) -> None:
		row = self._append(Field(""))
		self.table.selectRow(row)
		item = self.table.item(row, NAME_COLUMN)
		if item is not None:
			self.table.editItem(item)

	def _remove(self) -> None:
		current = self._current()
		if current is not None:
			self.table.removeRow(current)
			self._modified()
		self._enable()

	def _choose_image(self) -> None:
		current = self._current()
		if current is None:
			return
		chosen = section.choose_image(self)
		if chosen is None:
			return
		item = QTableWidgetItem(str(chosen))
		item.setData(CHOSEN, str(chosen))
		self.table.setItem(current, VALUE_COLUMN, item)

	def _choose_directory(self) -> None:
		chosen = choose_directory(self, self.directory.text())
		if chosen is not None:
			self.directory.setText(str(chosen))

	# ─── Enregistrement ────────────────────────────────────

	def _text(self, row: int, column: int) -> str:
		item = self.table.item(row, column)
		if item is None:
			return ""
		return item.text().strip()

	def fields(self) -> list[tuple[Field, Path | None]]:
		"""Les champs tels qu'ils sont réglés, chacun avec l'image choisie pour la radio, à copier ; lève Refused."""
		found: list[tuple[Field, Path | None]] = []
		names = set()
		for row in range(self.table.rowCount()):
			name = self._text(row, NAME_COLUMN)
			if NAME.fullmatch(name) is None:
				raise Refused(
					t(
						"Field “{name}”: an internal name has only lower-case letters without accent, digits and _, and"
						" starts with a letter."
					).format(name=name)
				)
			if name in names:
				raise Refused(t("Two fields are called “{name}”.").format(name=name))
			names.add(name)
			inherit = self.table.cellWidget(row, INHERIT_COLUMN)
			field = Field(
				name,
				self.kind_of(row),
				(isinstance(inherit, QCheckBox)) and (inherit.isChecked()),
				self._text(row, VALUE_COLUMN),
			)
			reason = refusal(field, field.value)
			if reason is not None:
				raise Refused(reason)
			found.append((field, self._chosen(row, field)))
		return found

	def _chosen(self, row: int, field: Field) -> Path | None:
		item = self.table.item(row, VALUE_COLUMN)
		if (field.kind != IMAGE) or (item is None):
			return None
		chosen = item.data(CHOSEN)
		if (isinstance(chosen, str)) and (chosen == field.value):
			return Path(chosen)
		return None

	def _directory(self) -> Path | None:
		text = self.directory.text().strip()
		if text == "":
			return None
		return Path(text)

	def save(self) -> bool:
		"""Vérifie, copie les images choisies pour la radio, puis écrit les champs et le répertoire."""
		directory = self._directory()
		try:
			fields = []
			for field, chosen in self.fields():
				fields.append(self._copied(field, chosen, directory))
			with self.open_base() as connection, connection.transaction():
				write_directory(connection, directory)
				write_fields(connection, fields)
		except Refused as refused:
			self.message.setText(str(refused))
			return False
		except psycopg.Error as error:
			self.message.setText(t("Without database: {error}").format(error=error))
			return False
		self.message.setText(t("Saved."))
		if self.saved is not None:
			self.saved()
		self._read()
		return True

	def _copied(self, field: Field, chosen: Path | None, directory: Path | None) -> Field:
		"""Le champ, avec la copie de l'image choisie pour la radio ; lève Refused."""
		if chosen is None:
			return field
		if directory is None:
			raise Refused(
				t("Choose the directory of the documents in the window of the metadata plugin, before an image.")
			)
		try:
			copy = documents.copy_image(chosen, directory, documents.copy_name(field.name, documents.RADIO, chosen))
		except (OSError, NotCreatedByMachinCast, ProtectedSoundFile) as error:
			raise Refused(t("The image {path} cannot be copied: {error}").format(path=chosen, error=error)) from error
		return Field(field.name, field.kind, field.inherit, str(copy))
