"""L'onglet « Alertes » de la fenêtre du plugin « push » (https://github.com/dascritch/machincast/issues/395) : une ligne par
contact, et une coche par moment où le prévenir (machincast_push.alerts), enregistrée aussitôt.

Un contact se crée et se modifie dans l'onglet « Destinations », que la fenêtre ouvre à la demande de celui-ci.
"""

from collections.abc import Mapping
from functools import partial

from PySide6.QtCore import QSignalBlocker, Qt, Signal
from PySide6.QtWidgets import (
	QAbstractItemView,
	QHBoxLayout,
	QHeaderView,
	QLabel,
	QMenu,
	QPushButton,
	QTableWidget,
	QTableWidgetItem,
	QVBoxLayout,
	QWidget,
)

from machincast.interface import intents
from machincast.plugins.repository import Unreachable
from machincast.shared.parameters import WrongSecretKey
from machincast_push import alerts
from machincast_push.model import Destination
from machincast_push.sharing import Shared
from machincast_push.texts import t
from machincast_push.transport import Transport

CONTACT, MODE, FIRST_MOMENT = range(3)
"""Les colonnes : le nom du contact, son mode d'envoi, puis une par moment."""
STATES = {False: Qt.CheckState.Unchecked, True: Qt.CheckState.Checked}


class AlertsTab(QWidget):
	saved = Signal(object)
	"""Une publication que cet onglet vient d'enregistrer."""
	asked = Signal(str)
	"""Un nouveau contact, à ce mode d'envoi."""
	edited = Signal(str)
	tested = Signal(str)

	def __init__(self, shared: Shared, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.setObjectName("alerts")
		self.shared = shared
		self.names: list[str] = []
		"""La clé du contact de chaque ligne."""
		self.hint = QLabel(
			t("Add the contacts to warn of a broadcast incident, then tick when: a tick is saved at once."), self
		)
		self.hint.setObjectName("alerts_hint")
		self.hint.setWordWrap(True)
		titles = [t(title) for title in ("Contact", "By", *(moment.title for moment in alerts.MOMENTS))]
		self.table = QTableWidget(0, len(titles), self)
		self.table.setObjectName("alerts_table")
		self.table.setHorizontalHeaderLabels(titles)
		self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
		self.table.horizontalHeader().setSectionResizeMode(CONTACT, QHeaderView.ResizeMode.Stretch)
		self.table.verticalHeader().hide()
		self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
		self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
		self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
		self.table.itemChanged.connect(self._change)
		self.table.itemSelectionChanged.connect(self._allow)
		self.new = QPushButton(intents.label(intents.ADD, t("New contact")), self)
		self.new.setObjectName("new_contact")
		self.new.setMenu(QMenu(self.new))
		self.edit = QPushButton(t("Edit the contact…"), self)
		self.edit.setObjectName("edit_contact")
		self.edit.clicked.connect(lambda: self.edited.emit(self.current_name()))
		self.test = QPushButton(t("Test the contact"), self)
		self.test.setObjectName("test_contact")
		self.test.clicked.connect(lambda: self.tested.emit(self.current_name()))
		buttons = QHBoxLayout()
		for button in (self.new, self.edit, self.test):
			buttons.addWidget(button)
		buttons.addStretch()
		layout = QVBoxLayout(self)
		layout.addWidget(self.hint)
		layout.addWidget(self.table)
		layout.addLayout(buttons)
		self.channels = shared.transports.channels()
		self._offer(self.channels)
		self.reload()

	def _offer(self, channels: Mapping[str, Transport]) -> None:
		"""Un nouveau contact par chacun de ces modes d'envoi ; sans aucun, l'onglet dit quoi activer."""
		for mode, transport in channels.items():
			self.new.menu().addAction(transport.label()).triggered.connect(partial(self._ask, mode))
		if channels == {}:
			self.new.setEnabled(False)
			self.hint.setText(
				t(
					"To warn someone, enable a plugin that sends messages, such as E-mail for Push, Signal for Push or"
					" Slack for Push: File → Broadcast service settings…, “Plugins” tab."
				)
			)

	def reload(self, chosen: str = "") -> None:
		"""Relit les contacts, et qui est prévenu ; choisit celui-ci, par sa clé."""
		found: list[Destination] = []
		told: list[set[str]] = []
		try:
			with self.shared.open_push() as repository:
				publications = repository.publications()
				told = [alerts.warned(publications, moment) for moment in alerts.MOMENTS]
				found = alerts.contacts(repository.destinations(), told, self.channels)
		except (Unreachable, WrongSecretKey) as error:
			self.shared.tell(t("The destinations cannot be read: {error}").format(error=error))
		self.names = [destination.name for destination in found]
		with QSignalBlocker(self.table):
			self.table.setRowCount(len(found))
			for row, destination in enumerate(found):
				self._fill(row, destination, told)
		if chosen in self.names:
			self.table.selectRow(self.names.index(chosen))
		self._allow()

	def _fill(self, row: int, destination: Destination, told: list[set[str]]) -> None:
		"""La ligne d'un contact ; told : les destinations que prévient chaque moment."""
		self.table.setItem(row, CONTACT, QTableWidgetItem(destination.display()))
		self.table.setItem(row, MODE, QTableWidgetItem(self.shared.transports.of(destination).label()))
		for column, warned in enumerate(told, FIRST_MOMENT):
			box = QTableWidgetItem()
			box.setCheckState(STATES[destination.name in warned])
			self.table.setItem(row, column, box)

	def _ask(self, mode: str, _checked: bool = False) -> None:  # noqa: FBT001, FBT002  # signal de Qt
		self.asked.emit(mode)

	def current_name(self) -> str:
		"""La clé du contact choisi ; les deux boutons qui la demandent attendent un choix."""
		return self.names[self.table.currentRow()]

	def _allow(self) -> None:
		chosen = self.table.currentRow() >= 0
		self.edit.setEnabled(chosen)
		self.test.setEnabled(chosen)

	def _change(self, box: QTableWidgetItem) -> None:
		"""Une coche change : les publications de son moment s'enregistrent, ou la coche revient."""
		ticked = box.checkState() == Qt.CheckState.Checked
		change = {False: alerts.unticked, True: alerts.ticked}[ticked]
		moment = alerts.MOMENTS[box.column() - FIRST_MOMENT]
		try:
			with self.shared.open_push() as repository:
				changed = change(repository.publications(), moment, self.names[box.row()])
				for publication in changed:
					repository.save_publication(publication)
		except Unreachable as error:
			with QSignalBlocker(self.table):
				box.setCheckState(STATES[not ticked])
			self.shared.notify(t("The publication cannot be saved: {error}").format(error=error), failure=True)
			return
		for publication in changed:
			self.saved.emit(publication)
