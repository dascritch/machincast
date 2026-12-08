"""La fenêtre de la diffusion en stream, dans Machin interface (https://github.com/dascritch/machincast/issues/386), menu
« Plugins » (point « interface.plugin_window », https://github.com/dascritch/machincast/issues/587).

Le tableau des destinations, une par ligne, en lecture : son nom, si elle est active, son adresse, son format, son débit
et son nom public. Chaque destination se règle dans sa fiche (machincast_streaming.card,
https://github.com/dascritch/machincast/issues/797), que « Ajouter une destination », « Modifier la destination » ou un
double-clic sur sa ligne ouvrent, et qui l'enregistre en base. « Retirer la destination », confirmé, la retire de la
base. Machin player relit les destinations de lui-même (machincast_streaming.streamer.RELOAD).
"""

from collections.abc import Callable

import psycopg
from PySide6.QtWidgets import (
	QAbstractItemView,
	QHBoxLayout,
	QLabel,
	QPushButton,
	QTableWidget,
	QTableWidgetItem,
	QVBoxLayout,
	QWidget,
)

from machincast.interface import dialogs, intents
from machincast.interface.columns import Columns
from machincast_streaming.card import DestinationCard
from machincast_streaming.destinations import (
	FORMATS,
	MODES,
	Connection,
	Destination,
	read_destinations,
	remove_destination,
)
from machincast_streaming.texts import t

NAME_COLUMN = 0
ACTIVE_COLUMN = 1
ADDRESS_COLUMN = 2
FORMAT_COLUMN = 3
BITRATE_COLUMN = 4
STREAM_NAME_COLUMN = 5
HEADERS = ("Name", "Active", "Address", "Format", "Bitrate", "Public name")
VIEW = "streaming-destination-list"
"""Le nom sous lequel les colonnes du tableau sont gardées (machincast.interface.columns)."""

Connect = Callable[[], Connection]


class StreamingWindow(QWidget):
	"""Les destinations de la diffusion en stream."""

	def __init__(self, connect: Connect, key: str | None, parent: QWidget | None = None, public_text: str = "") -> None:
		super().__init__(parent)
		self.setObjectName("streaming")
		self.open_base = connect
		self.key = key
		self.public_text = public_text
		self.card: DestinationCard | None = None
		"""La fiche ouverte, le temps de son réglage."""
		self.destinations: list[Destination] = []
		self.explanation = t(
			"The Icecast relays to which Machin player sends the on-air sound, captured on the monitoring port of the"
			" on-air sound card, with the public text of each sound as the title. The pre-listen is never streamed. A"
			" destination changed here is read again by Machin player within a minute."
		)
		self.message = QLabel(self.explanation, self)
		self.message.setObjectName("message")
		self.message.setWordWrap(True)
		self.table = QTableWidget(0, len(HEADERS), self)
		self.table.setObjectName("destinations")
		header_list = []
		for header in HEADERS:
			header_list.append(t(header))
		self.table.setHorizontalHeaderLabels(header_list)
		self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
		self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
		self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
		self.table.setAlternatingRowColors(True)
		self.table.verticalHeader().hide()
		self.columns = Columns(self.table, VIEW)
		self.add_button = QPushButton(intents.label(intents.ADD, t("Add a destination")), self)
		self.add_button.setObjectName("add")
		self.edit_button = QPushButton(t("Edit the destination"), self)
		self.edit_button.setObjectName("edit")
		self.remove_button = QPushButton(intents.label(intents.REMOVE, t("Remove the destination")), self)
		self.remove_button.setObjectName("remove")
		layout = QVBoxLayout(self)
		layout.addWidget(self.message)
		layout.addWidget(self.table, 1)
		line = QHBoxLayout()
		line.addWidget(self.add_button)
		line.addWidget(self.edit_button)
		line.addWidget(self.remove_button)
		line.addStretch()
		layout.addLayout(line)
		self.add_button.clicked.connect(self.add)
		self.edit_button.clicked.connect(self.edit)
		self.remove_button.clicked.connect(self.remove)
		self.table.itemSelectionChanged.connect(self._enable)
		self.table.cellDoubleClicked.connect(self._double_clicked)
		self.read()

	# ─── Lecture ───────────────────────────────────────────

	def read(self) -> None:
		"""Les destinations en base, sans leurs mots de passe."""
		try:
			with self.open_base() as connection, connection.transaction():
				self.destinations = read_destinations(connection, None)
		except psycopg.Error as error:
			self.message.setText(t("Without database: {error}").format(error=error))
			self.add_button.setEnabled(False)
			self.destinations = []
		self.table.setRowCount(0)
		for destination in self.destinations:
			self._show(destination)
		self._enable()

	def _show(self, destination: Destination) -> None:
		line = self.table.rowCount()
		self.table.insertRow(line)
		active = t("no")
		if destination.active:
			active = t("yes")
		label = destination.format
		if destination.format in FORMATS:
			label = FORMATS[destination.format].label
		mode = MODES.get(destination.mode, destination.mode)
		for column, text in (
			(NAME_COLUMN, destination.name),
			(ACTIVE_COLUMN, active),
			(ADDRESS_COLUMN, destination.address),
			(FORMAT_COLUMN, label),
			(BITRATE_COLUMN, t("{mode} {bitrate} kb/s").format(mode=mode, bitrate=destination.bitrate)),
			(STREAM_NAME_COLUMN, destination.stream_name),
		):
			self.table.setItem(line, column, QTableWidgetItem(text))

	# ─── Lignes ────────────────────────────────────────────

	def _current(self) -> int | None:
		rows = self.table.selectionModel().selectedRows()
		if rows == []:
			return None
		return rows[0].row()

	def _enable(self) -> None:
		selected = self._current() is not None
		self.edit_button.setEnabled(selected)
		self.remove_button.setEnabled(selected)

	def _double_clicked(self, line: int, _column: int) -> None:
		self.table.selectRow(line)
		self.edit()

	# ─── Fiches ────────────────────────────────────────────

	def open_card(self, stored: Destination | None) -> DestinationCard:
		"""La fiche d'une destination, ou d'une nouvelle ; enregistrée, le tableau se relit."""
		others = set()
		for destination in self.destinations:
			if (stored is None) or (destination.name != stored.name):
				others.add(destination.name)
		card = DestinationCard(self.open_base, self.key, stored, others, self.public_text, self)
		card.accepted.connect(self._saved)
		card.finished.connect(self._closed)
		self.card = card
		card.open()
		return card

	def add(self) -> DestinationCard:
		return self.open_card(None)

	def edit(self) -> DestinationCard | None:
		current = self._current()
		if current is None:
			return None
		return self.open_card(self.destinations[current])

	def _saved(self) -> None:
		self.read()
		self.message.setText(t("Saved."))

	def _closed(self) -> None:
		self.card = None

	def remove(self) -> bool:
		"""Retire la destination choisie de la base, une fois confirmé."""
		current = self._current()
		if current is None:
			return False
		name = self.destinations[current].name
		if not dialogs.confirm_deletion(
			self,
			t("Remove the destination"),
			t("Remove the destination “{name}”? Machin player stops sending to it within a minute.").format(name=name),
		):
			return False
		try:
			with self.open_base() as connection, connection.transaction():
				remove_destination(connection, name)
		except psycopg.Error as error:
			self.message.setText(t("Without database: {error}").format(error=error))
			return False
		self.read()
		self.message.setText(t("Removed."))
		return True
