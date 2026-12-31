"""La fenêtre du rappel des sauvegardes, dans Machin interface (https://github.com/dascritch/machincast/issues/828), menu
« Plugins » (point « interface.plugin_window ») : les derniers exports, et les deux délais."""

from dataclasses import replace
from datetime import datetime

from PySide6.QtWidgets import QFormLayout, QHBoxLayout, QLabel, QPushButton, QSpinBox, QVBoxLayout, QWidget

from machincast.interface import display
from machincast.plugins.repository import Unreachable
from machincast_backup_reminder.reminder import DATABASE, LONGEST, PARAMETERS, SHORTEST
from machincast_backup_reminder.texts import t
from machincast_backup_reminder.watch import Watch


def _exported(instant: datetime | None) -> str:
	if instant is None:
		return t("never")
	return display.date(instant)


class ReminderSettings(QWidget):
	def __init__(self, watch: Watch, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.setObjectName("backup_reminder")
		self.watch = watch
		self.message = QLabel(
			t(
				"MachinCast can be reinstalled after a breakdown from an export of its database and of its parameters,"
				" and from your sounds. This plugin reminds you to redo the exports that are too old; it copies nothing"
				" itself."
			),
			self,
		)
		self.message.setObjectName("message")
		self.message.setWordWrap(True)
		exports = watch.exports()
		self.database = QLabel(_exported(exports.get(DATABASE)), self)
		self.parameters = QLabel(_exported(exports.get(PARAMETERS)), self)
		self.first = self._days("first")
		self.later = self._days("later")
		self.save_button = QPushButton(t("Save"), self)
		self.save_button.setObjectName("save")
		self._layout()
		self._read()
		# « Enregistrer » n'est disponible qu'une fois un réglage changé (https://github.com/dascritch/machincast/issues/959).
		self.save_button.setEnabled(False)
		self.first.valueChanged.connect(self._modified)
		self.later.valueChanged.connect(self._modified)
		self.save_button.clicked.connect(self.save)

	def _days(self, name: str) -> QSpinBox:
		field = QSpinBox(self)
		field.setObjectName(name)
		field.setRange(SHORTEST, LONGEST)
		field.setSuffix(t(" days"))
		return field

	def _layout(self) -> None:
		form = QFormLayout()
		form.addRow(t("Last export of the database"), self.database)
		form.addRow(t("Last export of the parameters"), self.parameters)
		form.addRow(t("Remind after"), self.first)
		form.addRow(t("“Remind me later” waits"), self.later)
		end = QHBoxLayout()
		end.addStretch()
		end.addWidget(self.save_button)
		layout = QVBoxLayout(self)
		layout.addWidget(self.message)
		layout.addLayout(form)
		layout.addStretch()
		layout.addLayout(end)

	def _read(self) -> None:
		try:
			reminder = self.watch.reminder()
		except Unreachable as error:
			self.message.setText(t("Without database: {error}").format(error=error))
			return
		self.first.setValue(reminder.first)
		self.later.setValue(reminder.later)

	def _modified(self) -> None:
		self.save_button.setEnabled(True)

	def save(self) -> None:
		"""Un rappel déjà remis à plus tard le reste."""
		try:
			self.watch.keep(replace(self.watch.reminder(), first=self.first.value(), later=self.later.value()))
		except Unreachable as error:
			self.message.setText(t("Without database: {error}").format(error=error))
			return
		self.message.setText(t("Saved."))
		self.save_button.setEnabled(False)
