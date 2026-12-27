"""La fenêtre de la diffusion en stream, dans Machin interface (https://github.com/dascritch/machincast/issues/386), menu
« Plugins » (point « interface.plugin_window », https://github.com/dascritch/machincast/issues/587).

Le tableau des destinations, une par ligne, en lecture : d'abord « live », le témoin de son flux (celui du titre de la
fenêtre de l'interface, ⚠ en incident, rien si elle n'est pas active,
https://github.com/dascritch/machincast/issues/822), puis son nom, si elle est active, son adresse, son format, son débit
et son nom public. Le menu contextuel d'une ligne copie son URL de sortie, ou l'ouvre dans l'application de l'environnement. Chaque destination se règle dans sa fiche (machincast_streaming.card,
https://github.com/dascritch/machincast/issues/797), que « Ajouter une destination », « Modifier la destination » ou un
double-clic sur sa ligne ouvrent, et qui l'enregistre en base. « Retirer la destination », confirmé, la retire de la
base. Machin cast relit les destinations de lui-même (machincast_streaming.streamer.RELOAD).
"""

from collections.abc import Callable
from datetime import datetime

from PySide6.QtCore import QPoint, Qt, QTimer, QUrl
from PySide6.QtGui import QAction, QDesktopServices
from PySide6.QtWidgets import (
	QAbstractItemView,
	QApplication,
	QHBoxLayout,
	QLabel,
	QMenu,
	QPushButton,
	QTableWidget,
	QTableWidgetItem,
	QVBoxLayout,
	QWidget,
)

from machincast import service
from machincast.interface import dialogs, intents
from machincast.interface.broadcast_control import INCOMPLETE_SERVICE, INSTALLED_SERVICE
from machincast.interface.columns import Columns
from machincast.plugins.repository import Opener, Unreachable
from machincast.shared.cast_orders import Ask
from machincast_streaming.card import DestinationCard
from machincast_streaming.destinations import (
	FORMATS,
	MODES,
	Destination,
	valid_output_url,
)
from machincast_streaming.states import FAILED, LIVE, RETRY, WARNING, State
from machincast_streaming.streams_repository import StreamsRepository
from machincast_streaming.texts import t

LIVE_COLUMN = 0
NAME_COLUMN = 1
ACTIVE_COLUMN = 2
ADDRESS_COLUMN = 3
FORMAT_COLUMN = 4
BITRATE_COLUMN = 5
STREAM_NAME_COLUMN = 6
HEADERS = ("Live", "Name", "Active", "Address", "Format", "Bitrate", "Public name")
LIVE_POLL = 3000
"""Millisecondes entre deux lectures de l'état des flux."""
VIEW = "streaming-destination-list"
"""Le nom sous lequel les colonnes du tableau sont gardées (machincast.interface.columns)."""


class StreamingWindow(QWidget):
	"""Les destinations de la diffusion en stream."""

	def __init__(
		self,
		open_streams: Opener[StreamsRepository],
		key: str | None,
		ask: Ask,
		parent: QWidget | None = None,
		public_text: str = "",
	) -> None:
		super().__init__(parent)
		self.setObjectName("streaming")
		self.open_streams = open_streams
		self.key = key
		self.ask = ask
		"""Ordonne un test à Machin cast."""
		self.public_text = public_text
		self.card: DestinationCard | None = None
		"""La fiche ouverte, le temps de son réglage."""
		self.destinations: list[Destination] = []
		self.states: dict[str, State] = {}
		"""L'état de chaque flux, écrit par Machin cast (machincast_streaming.states)."""
		self.open_url: Callable[[str], bool] = lambda url: QDesktopServices.openUrl(QUrl(url))
		"""Ouvre l'URL dans l'application de l'environnement ; les scénarios le remplacent."""
		self.copy_text: Callable[[str], None] = lambda text: QApplication.clipboard().setText(text)
		self.explanation = t(
			"The Icecast relays to which MachinCast sends the on-air sound, captured on the monitoring port of the"
			" on-air sound card, with the public text of each sound as the title. The pre-listen is never streamed. A"
			" destination changed here is read again by MachinCast within a minute."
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
		self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
		self.table.customContextMenuRequested.connect(self._menu)
		self.live_timer = QTimer(self)
		self.live_timer.setInterval(LIVE_POLL)
		self.live_timer.timeout.connect(self.read_states)
		self.live_timer.start()
		self.table.itemSelectionChanged.connect(self._enable)
		self.table.cellDoubleClicked.connect(self._double_clicked)
		self.read()

	# ─── Lecture ───────────────────────────────────────────

	def read(self) -> None:
		"""Les destinations en base, sans leurs mots de passe."""
		try:
			with self.open_streams() as repository:
				self.destinations = repository.destinations(None)
		except Unreachable as error:
			self.message.setText(t("Without database: {error}").format(error=error))
			self.add_button.setEnabled(False)
			self.destinations = []
		self._read_states()
		self.table.setRowCount(0)
		for destination in self.destinations:
			self._show(destination)
		self._enable()

	def _read_states(self) -> None:
		try:
			with self.open_streams() as repository:
				self.states = repository.states()
		except Unreachable:
			self.states = {}

	def read_states(self) -> None:
		"""Relit l'état des flux, et leur témoin dans la colonne « live »."""
		self._read_states()
		for line, destination in enumerate(self.destinations):
			self.table.setItem(line, LIVE_COLUMN, QTableWidgetItem(self.live(destination)))

	def live(self, destination: Destination) -> str:
		"""Le témoin du flux, celui du titre de la fenêtre de l'interface : le carré du service si le flux est en cours,
		⚠ en incident, rien si la destination n'est pas active, ou sans nouvelle de Machin cast."""
		state = self.states.get(destination.name)
		if (not destination.active) or (state is None) or (not state.fresh(datetime.now().astimezone())):
			return ""
		if state.state == LIVE:
			if service.read_state().installed:
				return INSTALLED_SERVICE
			return INCOMPLETE_SERVICE
		if state.state in (RETRY, FAILED):
			return WARNING
		return ""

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
			(LIVE_COLUMN, self.live(destination)),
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

	# ─── Menu d'une ligne ──────────────────────────────────

	def _menu(self, position: QPoint) -> None:
		line = self.table.rowAt(position.y())
		if line < 0:
			return
		self.table.selectRow(line)
		menu = QMenu(self)
		for action in self.line_actions(line):
			menu.addAction(action)
		menu.exec(self.table.viewport().mapToGlobal(position))

	def line_actions(self, line: int) -> list[QAction]:
		"""Les entrées du menu contextuel d'une ligne, grisées sans URL de sortie valable
		(https://github.com/dascritch/machincast/issues/822)."""
		url = self.destinations[line].output_url
		copy = QAction(t("Copy the output URL"), self)
		copy.setObjectName("copy_output_url")
		copy.triggered.connect(lambda: self.copy_output_url(line))
		open_ = QAction(t("Open the output URL"), self)
		open_.setObjectName("open_output_url")
		open_.triggered.connect(lambda: self.open_output_url(line))
		for action in (copy, open_):
			action.setEnabled(valid_output_url(url))
		return [copy, open_]

	def copy_output_url(self, line: int) -> None:
		url = self.destinations[line].output_url
		self.copy_text(url)
		self.message.setText(t("Output URL copied: {url}").format(url=url))

	def open_output_url(self, line: int) -> None:
		self.open_url(self.destinations[line].output_url)

	# ─── Fiches ────────────────────────────────────────────

	def open_card(self, stored: Destination | None) -> DestinationCard:
		"""La fiche d'une destination, ou d'une nouvelle ; enregistrée, le tableau se relit."""
		others = set()
		for destination in self.destinations:
			if (stored is None) or (destination.name != stored.name):
				others.add(destination.name)
		card = DestinationCard(self.open_streams, self.key, self.ask, stored, others, self.public_text, self)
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
			t("Remove the destination “{name}”? MachinCast stops sending to it within a minute.").format(name=name),
		):
			return False
		try:
			with self.open_streams() as repository:
				repository.remove(name)
		except Unreachable as error:
			self.message.setText(t("Without database: {error}").format(error=error))
			return False
		self.read()
		self.message.setText(t("Removed."))
		return True
