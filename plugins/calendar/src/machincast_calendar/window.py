"""La fenêtre du plugin « calendrier », menu « Plugins » de Machin interface
(https://github.com/dascritch/machincast/issues/662, point « interface.plugin_window »).

Elle demande la présentation, par semaine ou par jour, les noms, publics ou internes, s'il faut inclure les sessions
annulées, indiquer les rediffusions, montrer les couleurs des émissions, les dates, et le format, PDF, HTML ou CSV ;
« Exporter… » demande où écrire le fichier, qui s'inscrit à la liste des fichiers de MachinCast : un fichier qui
existe hors de la liste n'est pas remplacé.
"""

from collections.abc import Callable
from datetime import date
from pathlib import Path

import psycopg
from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
	QCheckBox,
	QComboBox,
	QDateEdit,
	QFileDialog,
	QFormLayout,
	QLabel,
	QPushButton,
	QVBoxLayout,
	QWidget,
)

from machincast import created_files
from machincast.clock import Clock, SystemClock
from machincast.configuration import Configuration
from machincast_calendar import planning, rendering
from machincast_calendar.planning import CSV, DAY, FORMATS, INTERNAL, PUBLIC, WEEK, Connection, Options
from machincast_calendar.texts import t

LAYOUT_LABELS = ((WEEK, "By week"), (DAY, "By day"))
NAME_LABELS = ((PUBLIC, "Public names"), (INTERNAL, "Internal names"))
FORMAT_LABELS = {"pdf": "PDF, to print", "html": "HTML, for a web page", "csv": "CSV, for a spreadsheet"}
FILTERS = {"pdf": "PDF (*.pdf)", "html": "HTML (*.html)", "csv": "CSV (*.csv)"}


def _qdate(day: date) -> QDate:
	return QDate(day.year, day.month, day.day)


def _day(value: QDate) -> date:
	return date(value.year(), value.month(), value.day())


class CalendarWindow(QWidget):
	def __init__(
		self,
		configuration: Configuration,
		connect: Callable[[], Connection],
		parent: QWidget | None = None,
		clock: Clock | None = None,
	) -> None:
		super().__init__(parent)
		self.setObjectName("calendar")
		self.configuration = configuration
		self.open_base = connect
		self.clock = (clock) or (SystemClock())
		today = self.clock.now().date()
		lowest, highest = planning.bounds(today, configuration.database.retention)
		first, last = planning.default_dates(today)
		self.layout_choice = QComboBox(self)
		self.layout_choice.setObjectName("layout")
		for value, text in LAYOUT_LABELS:
			self.layout_choice.addItem(t(text), value)
		self.names = QComboBox(self)
		self.names.setObjectName("names")
		for value, text in NAME_LABELS:
			self.names.addItem(t(text), value)
		self.cancelled = QCheckBox(t("Include the cancelled sessions, marked “(cancelled)”"), self)
		self.cancelled.setObjectName("cancelled")
		self.reruns = QCheckBox(t("Mark the reruns: “(rerun of 02/12/2026)”"), self)
		self.reruns.setObjectName("reruns")
		self.reruns.setChecked(True)
		self.colours = QCheckBox(t("Colours of the shows, when a plugin gives them"), self)
		self.colours.setObjectName("colours")
		self.colours.setChecked(True)
		self.first = QDateEdit(_qdate(max(first, lowest)), self)
		self.first.setObjectName("first")
		self.last = QDateEdit(_qdate(min(last, highest)), self)
		self.last.setObjectName("last")
		for edit in (self.first, self.last):
			edit.setCalendarPopup(True)
			edit.setDateRange(_qdate(lowest), _qdate(highest))
			edit.setDisplayFormat("dd/MM/yyyy")
		self.first.dateChanged.connect(self._follow_first)
		self.format = QComboBox(self)
		self.format.setObjectName("format")
		for value in FORMATS:
			self.format.addItem(t(FORMAT_LABELS[value]), value)
		self.format.currentIndexChanged.connect(self._allow)
		self.export_button = QPushButton(t("Export…"), self)
		self.export_button.setObjectName("export")
		self.export_button.clicked.connect(self._ask_path)
		self.result = QLabel(self)
		self.result.setObjectName("result")
		self.result.setWordWrap(True)
		bounds_note = QLabel(
			t("From {lowest}, the oldest day the database keeps, to {highest}.").format(
				lowest=_qdate(lowest).toString("dd/MM/yyyy"), highest=_qdate(highest).toString("dd/MM/yyyy")
			),
			self,
		)
		bounds_note.setWordWrap(True)
		form = QFormLayout()
		form.addRow(t("Layout"), self.layout_choice)
		form.addRow(t("Names"), self.names)
		form.addRow(self.cancelled)
		form.addRow(self.reruns)
		form.addRow(self.colours)
		form.addRow(t("From"), self.first)
		form.addRow(t("To"), self.last)
		form.addRow(bounds_note)
		form.addRow(t("Format"), self.format)
		arrangement = QVBoxLayout(self)
		arrangement.addLayout(form)
		arrangement.addWidget(self.export_button)
		arrangement.addWidget(self.result)
		self._allow()

	def _follow_first(self) -> None:
		"""La fin ne précède pas le début."""
		if self.last.date() < self.first.date():
			self.last.setDate(self.first.date())

	def _allow(self) -> None:
		"""Un CSV n'a ni présentation ni couleurs à part : une session par ligne, sa couleur dans sa colonne."""
		self.layout_choice.setEnabled(self.format.currentData() != CSV)

	def options(self) -> Options:
		"""Les options telles que la fenêtre les montre."""
		return Options(
			first=_day(self.first.date()),
			last=_day(self.last.date()),
			layout=str(self.layout_choice.currentData()),
			names=str(self.names.currentData()),
			cancelled=self.cancelled.isChecked(),
			reruns=self.reruns.isChecked(),
			colours=self.colours.isChecked(),
			format=str(self.format.currentData()),
		)

	def _ask_path(self) -> None:
		options = self.options()
		suggested = Path.home() / f"planning-{options.first.isoformat()}-{options.last.isoformat()}.{options.format}"
		chosen, _filter = QFileDialog.getSaveFileName(
			self, t("Export the schedule"), str(suggested), FILTERS[options.format]
		)
		if chosen != "":
			self.export_to(Path(chosen))

	def export_to(self, path: Path) -> bool:
		"""Écrit le planning dans ce fichier, avec son extension ; vrai s'il est écrit. Un fichier qui existe hors de
		la liste des fichiers de MachinCast n'est pas remplacé."""
		options = self.options()
		if path.suffix.lower() != f".{options.format}":
			path = path.with_name(f"{path.name}.{options.format}")
		try:
			with self.open_base() as connection:
				found = planning.sessions(connection, options.first, options.last, cancelled=options.cancelled)
			data = rendering.exported(found, options, self.configuration.metadata.public_text)
			created_files.check(path)
			path.write_bytes(data)
			created_files.record([path])
		except (OSError, psycopg.Error) as error:
			self.result.setText(t("The schedule cannot be exported: {error}").format(error=error))
			return False
		self.result.setText(t("{count} sessions exported to {path}.").format(count=len(found), path=path))
		return True
