"""La fenêtre de l'audit des rotations, dans Machin interface (https://github.com/dascritch/machincast/issues/433), menu
« Plugins » (point « interface.plugin_window », https://github.com/dascritch/machincast/issues/587).

En haut, l'événement estimé, le premier fil musical par défaut. Puis une ligne par banque de sa liste : ses titres
jouables, ses appels par cycle, le temps estimé entre deux passages d'un même titre, et les passages d'un titre par
semaine, pour la liste diffusée 24/24 et 7/7 ; si elle est surveillée, l'intervalle visé et sa marge, en heures, et
l'état de sa rotation, qui suit les valeurs saisies. « Enregistrer » écrit l'événement choisi, que lisent les fiches
des banques, et les rotations visées, dans une transaction.
"""

from dataclasses import dataclass

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
	QAbstractItemView,
	QCheckBox,
	QComboBox,
	QDoubleSpinBox,
	QFormLayout,
	QHBoxLayout,
	QLabel,
	QPushButton,
	QTableWidget,
	QTableWidgetItem,
	QVBoxLayout,
	QWidget,
)

from machincast.interface.columns import Columns
from machincast.interface.display import NUMBERS
from machincast.plugins.repository import Opener, Unreachable
from machincast_rotation_audit.estimate import Rotation, Target, estimated, rotations, status
from machincast_rotation_audit.rotations_repository import RotationsRepository
from machincast_rotation_audit.texts import STATES, duration, per_week, t

BANK_COLUMN = 0
TITLES_COLUMN = 1
CYCLE_COLUMN = 2
INTERVAL_COLUMN = 3
WEEK_COLUMN = 4
WATCHED_COLUMN = 5
TARGET_COLUMN = 6
MARGIN_COLUMN = 7
STATE_COLUMN = 8
HEADERS = ("Bank", "Titles", "Per cycle", "Interval", "Per week", "Watched", "Target", "Margin", "State")
VIEW = "rotation-audit"
"""Le nom sous lequel les colonnes du tableau sont gardées (machincast.interface.columns)."""
DEFAULT = Target(4.0, 1.0)
"""La rotation visée d'une banque qui vient d'être surveillée : un titre toutes les 4 heures, à une heure près."""


@dataclass
class Row:
	"""Une ligne du tableau : la rotation estimée, et les champs de sa rotation visée."""

	rotation: Rotation
	watched: QCheckBox
	target: QDoubleSpinBox
	margin: QDoubleSpinBox

	def chosen(self) -> Target | None:
		if not self.watched.isChecked():
			return None
		return Target(self.target.value(), self.margin.value())


def _number(text: str) -> QTableWidgetItem:
	item = QTableWidgetItem(text)
	item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
	return item


class RotationSettings(QWidget):
	"""Les rotations estimées d'un événement, et les rotations visées."""

	def __init__(self, open_rotations: Opener[RotationsRepository], parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.setObjectName("rotation_audit")
		self.open_rotations = open_rotations
		self.message = QLabel(
			t(
				"The estimated time between two plays of a same title of each bank of the list of the event, and the"
				" plays of a title per week, for the list on air 24/7. Each watched bank has its target interval and"
				" its margin, in hours: its card warns of a rotation outside them, without refusing anything."
			),
			self,
		)
		self.message.setObjectName("message")
		self.message.setWordWrap(True)
		self.event_choice = QComboBox(self)
		self.event_choice.setObjectName("event")
		self.table = QTableWidget(0, len(HEADERS), self)
		self.table.setObjectName("rotations")
		header_list = []
		for header in HEADERS:
			header_list.append(t(header))
		self.table.setHorizontalHeaderLabels(header_list)
		self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
		self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
		self.table.setAlternatingRowColors(True)
		self.table.verticalHeader().hide()
		self.columns = Columns(self.table, VIEW)
		self.save_button = QPushButton(t("Save"), self)
		self.save_button.setObjectName("save")
		self.rows: list[Row] = []
		self.targets: dict[int, Target | None] = {}
		"""Les rotations visées, lues puis saisies, par banque : None, plus surveillée."""
		self._layout()
		self.save_button.clicked.connect(self.save)
		self._read()
		self.event_choice.currentIndexChanged.connect(self._estimate)
		# « Enregistrer » n'est disponible qu'une fois un réglage changé (https://github.com/dascritch/machincast/issues/959).
		self.save_button.setEnabled(False)
		self.event_choice.currentIndexChanged.connect(self._modified)

	def _layout(self) -> None:
		layout = QVBoxLayout(self)
		layout.addWidget(self.message)
		form = QFormLayout()
		form.addRow(t("Event"), self.event_choice)
		layout.addLayout(form)
		layout.addWidget(self.table, 1)
		end = QHBoxLayout()
		end.addStretch()
		end.addWidget(self.save_button)
		layout.addLayout(end)

	# ─── Lecture ───────────────────────────────────────────

	def _read(self) -> None:
		"""Les événements, l'événement choisi, les rotations visées, puis l'estimation."""
		try:
			with self.open_rotations() as stored:
				found = stored.events()
				chosen = estimated(found, stored.chosen())
				targets = stored.targets()
		except Unreachable as error:
			self.message.setText(t("Without database: {error}").format(error=error))
			self.save_button.setEnabled(False)
			return
		self.targets = dict(targets)
		self.event_choice.blockSignals(True)
		self.event_choice.clear()
		for event in found:
			self.event_choice.addItem(event.name, event.identifier)
		if chosen is not None:
			self.event_choice.setCurrentIndex(self.event_choice.findData(chosen.identifier))
		self.event_choice.blockSignals(False)
		if found == []:
			self.message.setText(t("No event has a play list."))
			self.save_button.setEnabled(False)
		self._estimate()

	def _modified(self) -> None:
		self.save_button.setEnabled(self.event_choice.count() > 0)

	def chosen(self) -> int | None:
		"""L'événement estimé."""
		identifier = self.event_choice.currentData()
		if isinstance(identifier, int):
			return identifier
		return None

	def _estimate(self) -> None:
		"""Les rotations de l'événement choisi ; les rotations visées saisies restent."""
		self._keep()
		event = self.chosen()
		found: list[Rotation] = []
		if event is not None:
			try:
				with self.open_rotations() as stored:
					found = rotations(stored.play_list(event))
			except Unreachable as error:
				self.message.setText(t("Without database: {error}").format(error=error))
		self.table.setRowCount(0)
		self.rows = []
		for rotation in found:
			self._append(rotation)

	def _keep(self) -> None:
		for row in self.rows:
			self.targets[row.rotation.bank] = row.chosen()

	def _append(self, rotation: Rotation) -> None:
		line = self.table.rowCount()
		self.table.insertRow(line)
		bank = QTableWidgetItem(rotation.name)
		bank.setData(Qt.ItemDataRole.UserRole, rotation.bank)
		self.table.setItem(line, BANK_COLUMN, bank)
		self.table.setItem(line, TITLES_COLUMN, _number(str(rotation.titles)))
		self.table.setItem(line, CYCLE_COLUMN, _number(str(rotation.slots)))
		self.table.setItem(line, INTERVAL_COLUMN, _number(duration(rotation.interval)))
		self.table.setItem(line, WEEK_COLUMN, _number(per_week(rotation.per_week())))
		target = self.targets.get(rotation.bank)
		row = Row(rotation, QCheckBox(self.table), self._hours(), self._hours())
		shown = target
		if shown is None:
			shown = DEFAULT
		row.target.setValue(shown.interval)
		row.margin.setValue(shown.margin)
		row.watched.setChecked(target is not None)
		self.table.setCellWidget(line, WATCHED_COLUMN, row.watched)
		self.table.setCellWidget(line, TARGET_COLUMN, row.target)
		self.table.setCellWidget(line, MARGIN_COLUMN, row.margin)
		self.table.setItem(line, STATE_COLUMN, QTableWidgetItem(""))
		self.rows.append(row)
		row.watched.toggled.connect(lambda: self._follow(line))
		row.target.valueChanged.connect(lambda: self._follow(line))
		row.margin.valueChanged.connect(lambda: self._follow(line))
		for signal in (row.watched.toggled, row.target.valueChanged, row.margin.valueChanged):
			signal.connect(self._modified)
		self._follow(line)

	def _hours(self) -> QDoubleSpinBox:
		field = QDoubleSpinBox(self.table)
		field.setLocale(NUMBERS)
		field.setDecimals(2)
		field.setRange(0, 24 * 365)
		field.setSingleStep(0.5)
		field.setSuffix(" h")
		return field

	def _follow(self, line: int) -> None:
		"""L'état de la rotation suit la case et les valeurs saisies ; une banque non surveillée n'en a pas."""
		row = self.rows[line]
		target = row.chosen()
		row.target.setEnabled(target is not None)
		row.margin.setEnabled(target is not None)
		text = ""
		if target is not None:
			text = t(STATES[status(row.rotation, target)])
		item = self.table.item(line, STATE_COLUMN)
		if item is not None:
			item.setText(text)

	# ─── Enregistrement ────────────────────────────────────

	def save(self) -> bool:
		"""Écrit l'événement choisi et les rotations visées."""
		self._keep()
		try:
			with self.open_rotations() as stored:
				stored.save(self.chosen(), self.targets)
		except Unreachable as error:
			self.message.setText(t("Without database: {error}").format(error=error))
			return False
		self.save_button.setEnabled(False)
		self.message.setText(t("Saved."))
		return True
