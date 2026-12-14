"""La fenêtre de la diffusion en stream, dans Machin interface (https://github.com/dascritch/machincast/issues/386), menu
« Plugins » (point « interface.plugin_window », https://github.com/dascritch/machincast/issues/587).

Le tableau des destinations, une par ligne : son nom, si elle est active, son adresse, le compte et le mot de passe de
la source, son format, son mode, son débit et son nom public. Le mot de passe en base ne se montre jamais : son champ
vide le garde. « Enregistrer » vérifie chaque destination, puis écrit le tout dans une transaction, au rôle
machincast_interface, le mot de passe chiffré par la clé parameters.key de machincast.toml ; une destination retirée
part. Machin player relit les destinations de lui-même (machincast_streaming.streamer.RELOAD).
"""

from collections.abc import Callable
from dataclasses import dataclass

import psycopg
from PySide6.QtGui import QStandardItemModel
from PySide6.QtWidgets import (
	QAbstractItemView,
	QCheckBox,
	QComboBox,
	QHBoxLayout,
	QLabel,
	QLineEdit,
	QPushButton,
	QSpinBox,
	QTableWidget,
	QTableWidgetItem,
	QVBoxLayout,
	QWidget,
)

from machincast.interface import intents
from machincast.interface.columns import Columns
from machincast.shared import parameters
from machincast_streaming.destinations import (
	FORMATS,
	MODES,
	OGG,
	VBR,
	Connection,
	Destination,
	read_destinations,
	refusal,
	write_destinations,
)
from machincast_streaming.texts import t

NAME_COLUMN = 0
ACTIVE_COLUMN = 1
ADDRESS_COLUMN = 2
ACCOUNT_COLUMN = 3
PASSWORD_COLUMN = 4
FORMAT_COLUMN = 5
MODE_COLUMN = 6
BITRATE_COLUMN = 7
STREAM_NAME_COLUMN = 8
HEADERS = ("Name", "Active", "Address", "Account", "Password", "Format", "Mode", "Bitrate (kb/s)", "Public name")
VIEW = "streaming-destinations"
"""Le nom sous lequel les colonnes du tableau sont gardées (machincast.interface.columns)."""

Connect = Callable[[], Connection]


class Refused(Exception):
	"""Ce qui empêche d'enregistrer les destinations."""


@dataclass
class Row:
	"""Les champs d'une ligne qui ne sont pas du texte."""

	active: QCheckBox
	password: QLineEdit
	format: QComboBox
	mode: QComboBox
	bitrate: QSpinBox


class StreamingWindow(QWidget):
	"""Les destinations de la diffusion en stream."""

	def __init__(self, connect: Connect, key: str | None, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.setObjectName("streaming")
		self.open_base = connect
		self.key = key
		self.message = QLabel(
			t(
				"The Icecast relays to which Machin player sends the on-air sound, captured on the monitoring port of"
				" the on-air sound card, with the public text of each sound as the title. The pre-listen is never"
				" streamed. A destination changed here is read again by Machin player within a minute."
			),
			self,
		)
		self.message.setObjectName("message")
		self.message.setWordWrap(True)
		self.table = QTableWidget(0, len(HEADERS), self)
		self.table.setObjectName("destinations")
		header_list = []
		for header in HEADERS:
			header_list.append(t(header))
		self.table.setHorizontalHeaderLabels(header_list)
		self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
		self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
		self.table.setAlternatingRowColors(True)
		self.table.verticalHeader().hide()
		self.columns = Columns(self.table, VIEW)
		self.rows: list[Row] = []
		self.add_button = QPushButton(intents.label(intents.ADD, t("Add a destination")), self)
		self.add_button.setObjectName("add")
		self.remove_button = QPushButton(intents.label(intents.REMOVE, t("Remove the destination")), self)
		self.remove_button.setObjectName("remove")
		self.save_button = QPushButton(t("Save"), self)
		self.save_button.setObjectName("save")
		layout = QVBoxLayout(self)
		layout.addWidget(self.message)
		layout.addWidget(self.table, 1)
		line = QHBoxLayout()
		line.addWidget(self.add_button)
		line.addWidget(self.remove_button)
		line.addStretch()
		line.addWidget(self.save_button)
		layout.addLayout(line)
		self.add_button.clicked.connect(self.add)
		self.remove_button.clicked.connect(self._remove)
		self.save_button.clicked.connect(self.save)
		self.table.itemSelectionChanged.connect(self._enable)
		self._read()

	# ─── Lecture ───────────────────────────────────────────

	def _read(self) -> None:
		try:
			with self.open_base() as connection, connection.transaction():
				found = read_destinations(connection, None)
		except psycopg.Error as error:
			self.message.setText(t("Without database: {error}").format(error=error))
			self.save_button.setEnabled(False)
			self._enable()
			return
		self.table.setRowCount(0)
		self.rows = []
		for destination in found:
			self.add(destination, stored=True)
		self._enable()

	def add(self, destination: Destination | None = None, *, stored: bool = False) -> int:
		"""Une ligne de plus : la destination en base, sans son mot de passe, ou une nouvelle."""
		if destination is None:
			destination = Destination("", "")
		line = self.table.rowCount()
		self.table.insertRow(line)
		self.table.setItem(line, NAME_COLUMN, QTableWidgetItem(destination.name))
		self.table.setItem(line, ADDRESS_COLUMN, QTableWidgetItem(destination.address))
		self.table.setItem(line, ACCOUNT_COLUMN, QTableWidgetItem(destination.user))
		self.table.setItem(line, STREAM_NAME_COLUMN, QTableWidgetItem(destination.stream_name))
		row = Row(
			QCheckBox(self.table), QLineEdit(self.table), QComboBox(self.table), QComboBox(self.table), QSpinBox()
		)
		row.active.setChecked(destination.active)
		row.password.setEchoMode(QLineEdit.EchoMode.Password)
		if stored:
			row.password.setPlaceholderText(t("unchanged"))
		for value, format_ in FORMATS.items():
			row.format.addItem(format_.label, value)
		row.format.setCurrentIndex(max(row.format.findData(destination.format), 0))
		for value, text in MODES.items():
			row.mode.addItem(text, value)
		row.mode.setCurrentIndex(max(row.mode.findData(destination.mode), 0))
		row.bitrate.setParent(self.table)
		row.bitrate.setRange(8, 320)
		row.bitrate.setValue(destination.bitrate)
		for column, widget in (
			(ACTIVE_COLUMN, row.active),
			(PASSWORD_COLUMN, row.password),
			(FORMAT_COLUMN, row.format),
			(MODE_COLUMN, row.mode),
			(BITRATE_COLUMN, row.bitrate),
		):
			self.table.setCellWidget(line, column, widget)
		self.rows.append(row)
		row.format.currentIndexChanged.connect(lambda: self._follow_format(row))
		self._follow_format(row)
		return line

	def _follow_format(self, row: Row) -> None:
		"""Le débit variable borné n'est proposé qu'en Ogg Vorbis."""
		ogg = row.format.currentData() == OGG
		model = row.mode.model()
		if isinstance(model, QStandardItemModel):
			model.item(row.mode.findData(VBR)).setEnabled(ogg)

	# ─── Lignes ────────────────────────────────────────────

	def _current(self) -> int | None:
		rows = self.table.selectionModel().selectedRows()
		if rows == []:
			return None
		return rows[0].row()

	def _enable(self) -> None:
		self.remove_button.setEnabled(self._current() is not None)

	def _remove(self) -> None:
		current = self._current()
		if current is not None:
			self.table.removeRow(current)
			del self.rows[current]
		self._enable()

	# ─── Enregistrement ────────────────────────────────────

	def _text(self, line: int, column: int) -> str:
		item = self.table.item(line, column)
		if item is None:
			return ""
		return item.text().strip()

	def destinations(self) -> list[Destination]:
		"""Les destinations telles qu'elles sont réglées ; lève Refused."""
		found = []
		names = set()
		for line, row in enumerate(self.rows):
			destination = Destination(
				self._text(line, NAME_COLUMN),
				self._text(line, ADDRESS_COLUMN),
				self._text(line, ACCOUNT_COLUMN),
				row.password.text(),
				str(row.format.currentData()),
				str(row.mode.currentData()),
				row.bitrate.value(),
				row.active.isChecked(),
				self._text(line, STREAM_NAME_COLUMN),
			)
			reason = refusal(destination)
			if reason is not None:
				raise Refused(reason)
			if destination.name in names:
				raise Refused(t("Two destinations are called “{name}”.").format(name=destination.name))
			names.add(destination.name)
			found.append(destination)
		return found

	def save(self) -> bool:
		"""Vérifie, puis écrit les destinations."""
		try:
			destinations = self.destinations()
			with self.open_base() as connection, connection.transaction():
				write_destinations(connection, destinations, self.key)
		except Refused as refused:
			self.message.setText(str(refused))
			return False
		except psycopg.Error as error:
			self.message.setText(t("Without database: {error}").format(error=error))
			return False
		except (parameters.MissingSecretKey, parameters.WrongSecretKey) as error:
			self.message.setText(str(error))
			return False
		self._read()
		self.message.setText(t("Saved."))
		return True
