"""La fenêtre du plugin « calendrier », menu « Plugins » de Machin interface
(https://github.com/dascritch/machincast/issues/662, point « interface.plugin_window »).

Elle demande la présentation, par semaine ou par jour, les noms, publics ou internes, s'il faut inclure les sessions
annulées, indiquer les rediffusions, montrer les couleurs des émissions, les dates, et le format, PDF, HTML ou CSV ;
« Garder ces réglages pour les prochains exports », cochée, les garde en base à chaque export (machincast_calendar.settings), et
la fenêtre les reprend à son ouverture. « Exporter… » demande où écrire le fichier, qui s'inscrit à la liste des fichiers de MachinCast : un fichier qui
existe hors de la liste n'est pas remplacé.
"""

from datetime import date, timedelta
from pathlib import Path

from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
	QCheckBox,
	QComboBox,
	QDateEdit,
	QFileDialog,
	QFormLayout,
	QGroupBox,
	QLabel,
	QPushButton,
	QVBoxLayout,
	QWidget,
)

from machincast import created_files
from machincast.clock import Clock, SystemClock
from machincast.configuration import Configuration
from machincast.interface.table_formats import offered, with_extension
from machincast.plugins.repository import Opener, Unreachable
from machincast.plugins.tables import TableFormat
from machincast.shared import week as first_day
from machincast.shared.grid import DAY_NAMES
from machincast.shared.metadata import fields as metadata_fields
from machincast_calendar import planning, rendering, settings
from machincast_calendar.planning import CSV, DAY, FORMATS, INTERNAL, PUBLIC, TYPICAL, WEEK, Options
from machincast_calendar.planning_repository import PlanningRepository
from machincast_calendar.texts import t

LAYOUT_LABELS = ((WEEK, "By week"), (DAY, "By day"), (TYPICAL, "Typical week"))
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
		open_planning: Opener[PlanningRepository],
		parent: QWidget | None = None,
		clock: Clock | None = None,
	) -> None:
		super().__init__(parent)
		self.setObjectName("calendar")
		self.configuration = configuration
		self.open_planning = open_planning
		self.clock = (clock) or (SystemClock())
		today = self.clock.now().date()
		lowest, highest = planning.bounds(today, configuration.database.retention)
		kept = self._read_kept()
		first, _last = planning.default_dates(today)
		last = first + timedelta(days=kept.days - 1)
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
		self.details = QCheckBox(t("Hours and priority in the blocks, by week"), self)
		self.details.setObjectName("details")
		self.metadata: dict[str, QCheckBox] = {}
		"""Une case par champ de métadonnées qu'un plugin donne (https://github.com/dascritch/machincast/issues/649)."""
		for name in metadata_fields():
			box = QCheckBox(name, self)
			box.setObjectName(f"metadata_{name}")
			self.metadata[name] = box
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
		self.layout_choice.currentIndexChanged.connect(self._allow)
		self.keep = QCheckBox(t("Keep these settings for the next exports"), self)
		self.keep.setObjectName("keep")
		# Le premier jour de la semaine réglé (https://github.com/dascritch/machincast/issues/762).
		self.keep.setToolTip(
			t(
				"Kept in the database, for every computer of the station: the period starts again on the {day} of its week"
			).format(day=DAY_NAMES[first_day.first()])
		)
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
		form.addRow(self.details)
		if self.metadata != {}:
			fields = QGroupBox(t("Metadata to show"), self)
			fields.setObjectName("metadata")
			inner = QVBoxLayout(fields)
			for box in self.metadata.values():
				inner.addWidget(box)
			form.addRow(fields)
		form.addRow(t("From"), self.first)
		form.addRow(t("To"), self.last)
		form.addRow(bounds_note)
		form.addRow(t("Format"), self.format)
		form.addRow(self.keep)
		arrangement = QVBoxLayout(self)
		arrangement.addLayout(form)
		arrangement.addWidget(self.export_button)
		arrangement.addWidget(self.result)
		self._show_kept(kept)
		self._allow()

	def _read_kept(self) -> settings.Kept:
		"""Les réglages gardés ; ceux par défaut si la base ne les donne pas."""
		try:
			with self.open_planning() as repository:
				return repository.kept()
		except Unreachable:
			return settings.Kept()

	def _show_kept(self, kept: settings.Kept) -> None:
		for box, value in ((self.layout_choice, kept.layout), (self.names, kept.names), (self.format, kept.format)):
			box.setCurrentIndex(max(box.findData(value), 0))
		self.cancelled.setChecked(kept.cancelled)
		self.reruns.setChecked(kept.reruns)
		self.colours.setChecked(kept.colours)
		self.details.setChecked(kept.details)
		for name, field_box in self.metadata.items():
			field_box.setChecked(name in kept.metadata)
		self.keep.setChecked(kept.keep)

	def kept(self) -> settings.Kept:
		"""Les réglages à garder, tels que la fenêtre les montre."""
		options = self.options()
		return settings.Kept(
			layout=options.layout,
			names=options.names,
			cancelled=options.cancelled,
			reruns=options.reruns,
			colours=options.colours,
			format=options.format,
			days=(options.last - options.first).days + 1,
			keep=self.keep.isChecked(),
			metadata=options.metadata,
			details=options.details,
		)

	def _follow_first(self) -> None:
		"""La fin ne précède pas le début."""
		if self.last.date() < self.first.date():
			self.last.setDate(self.first.date())

	def _allow(self) -> None:
		"""Un CSV n'a ni présentation ni couleurs à part : une session par ligne, sa couleur dans sa colonne. La semaine
		type n'a pas de dates à choisir (https://github.com/dascritch/machincast/issues/817)."""
		grid = (self.format.currentData() != CSV) and (self.layout_choice.currentData() != DAY)
		typical = (self.format.currentData() != CSV) and (self.layout_choice.currentData() == TYPICAL)
		self.layout_choice.setEnabled(self.format.currentData() != CSV)
		self.details.setEnabled(grid)
		self.first.setEnabled(not typical)
		self.last.setEnabled(not typical)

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
			metadata=self._chosen_metadata(),
			details=self.details.isChecked(),
		)

	def _chosen_metadata(self) -> tuple[str, ...]:
		chosen = []
		for name, field_box in self.metadata.items():
			if field_box.isChecked():
				chosen.append(name)
		return tuple(chosen)

	def _ask_path(self) -> None:
		options = self.options()
		name = f"planning-{options.first.isoformat()}-{options.last.isoformat()}"
		if self._typical(options):
			name = "planning-typical-week"
		suggested = Path.home() / f"{name}.{options.format}"
		formats = {FILTERS[options.format]: rendering.CSV_TABLE}
		if options.format == CSV:
			formats |= offered(self)
		chosen, filter_ = QFileDialog.getSaveFileName(
			self, t("Export the schedule"), str(suggested), ";;".join(formats)
		)
		if chosen != "":
			self.export_to(Path(chosen), formats[filter_])

	def export_to(self, path: Path, table_format: TableFormat = rendering.CSV_TABLE) -> bool:
		"""Écrit le planning dans ce fichier, avec son extension ; vrai s'il est écrit. Un fichier qui existe hors de
		la liste des fichiers de MachinCast n'est pas remplacé. table_format : le format choisi pour un tableur."""
		options = self.options()
		extension = {CSV: table_format.extension}.get(options.format, f".{options.format}")
		path = with_extension(path, extension)
		try:
			found = self._sessions(options)
			data = rendering.exported(found, options, self.configuration.metadata.public_text, table_format)
			created_files.check(path)
			path.write_bytes(data)
			created_files.record([path])
		except (OSError, Unreachable) as error:
			self.result.setText(t("The schedule cannot be exported: {error}").format(error=error))
			return False
		self.result.setText(t("{count} sessions exported to {path}.").format(count=len(found), path=path))
		self._keep_settings()
		return True

	def _sessions(self, options: Options) -> list[planning.Session]:
		with self.open_planning() as repository:
			if self._typical(options):
				return planning.typical_sessions(repository.typical_week(planning.typical_days()))
			events, names = repository.grid_with_deleted(), repository.public_names()
		return planning.sessions(events, names, options.first, options.last, cancelled=options.cancelled)

	def _typical(self, options: Options) -> bool:
		"""La semaine type, qui n'a ni dates ni CSV (https://github.com/dascritch/machincast/issues/817)."""
		return (options.layout == TYPICAL) and (options.format != CSV)

	def _keep_settings(self) -> None:
		"""Les réglages de l'export réussi, gardés ; une base qui les refuse ne change rien à l'export."""
		try:
			with self.open_planning() as repository:
				repository.keep(self.kept())
		except Unreachable as error:
			self.result.setText(self.result.text() + " " + t("The settings are not kept: {error}").format(error=error))
