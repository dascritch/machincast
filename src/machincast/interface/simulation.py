"""Écran de simulation (https://github.com/dascritch/machincast/issues/37, spec § 8.7).

L'onglet « Simulation » (SimulationScreen), qui se ferme, s'ouvre par « Affichage → Ouvrir l'onglet Simulation »
(machincast.interface.window). On y règle le début et la fin de la période, d'abord de l'heure qu'il est, à la
minute, à une heure plus tard. « Simuler » lance Machin player --simulation (simulation_command), par le Python de
l'interface et avec sa configuration, dans un processus à part (QProcess) : l'interface reste utilisable, et la
simulation garde le rôle de la lecture en base, où elle n'écrit rien (spec § 5.5). Ses sorties vont dans un répertoire
temporaire, propre à l'onglet et effacé à sa fermeture : jamais dans les sorties de la configuration. Pendant ce temps, la
table est grisée, sous un encadré (Computation) qui montre où en est la simulation, d'après la sortie standard du
processus (--progress, https://github.com/dascritch/machincast/issues/996).

À la fin du processus, la table montre les passages de son CSV, avec l'artiste et le titre masqués comme sur la page
publique, et son champ « Filtrer… » et ses filtres (https://github.com/dascritch/machincast/issues/827, machincast.interface.simulated_plays)
n'en gardent qu'une partie ; la liste, les alertes et incidents qu'il a signalés sur sa sortie d'erreur (« simulation : … »). Un échec
donne la dernière ligne de sa sortie d'erreur. « Exporter… » enregistre l'une des trois sorties, .csv, .pls ou .html, réduite aux passages montrés,
selon le filtre choisi dans le sélecteur de fichier (dialogs.choose_export) ; le nom reçoit l'extension du format
s'il ne l'a pas déjà : un export ne peut donc jamais remplacer un fichier sonore
(https://github.com/dascritch/machincast/issues/96, machincast.protection).
"""

import csv
import logging
import shutil
import sys
import tempfile
from collections.abc import Callable
from datetime import datetime, timedelta
from functools import partial
from pathlib import Path
from typing import cast

from PySide6.QtCore import QDate, QDateTime, QModelIndex, QProcess, Qt, QTime, Signal
from PySide6.QtGui import QStandardItem, QStandardItemModel
from PySide6.QtWidgets import (
	QAbstractItemView,
	QDateTimeEdit,
	QGridLayout,
	QHBoxLayout,
	QLabel,
	QLineEdit,
	QListWidget,
	QPushButton,
	QTableView,
	QVBoxLayout,
	QWidget,
)

from machincast.clock import Clock
from machincast.i18n import _, counted, ngettext
from machincast.interface import answering_sounds, dialogs, display, kinds, scrolling, simulation_sound
from machincast.interface.columns import Columns
from machincast.interface.default_screen import BANK_COLUMN, EVENT_COLUMN, ITEM, EventStripe
from machincast.interface.filters import Filter, directory, of_play
from machincast.interface.progress import ProgressFrame
from machincast.interface.reading import read_or
from machincast.interface.row_hover import banked
from machincast.interface.search_repository import SearchRepository
from machincast.interface.simulated_events_repository import SimulatedEventsRepository
from machincast.interface.simulated_plays import SimulatedPlays
from machincast.interface.table_filters import TableFilters
from machincast.interface.table_formats import offered, save, with_extension
from machincast.log import TIMESTAMP
from machincast.player.simulation import default_name
from machincast.plugins.tables import TableFormat
from machincast.shared import montage

log = logging.getLogger(__name__)

PERIOD = timedelta(hours=1)
"""Durée de la période proposée à l'ouverture de l'onglet."""
NAME = "simulation"
"""Nom des sorties dans le répertoire temporaire de l'onglet."""
DATE_FORMAT = "yyyy-MM-dd HH:mm"
COLUMNS = (
	_("Start"),
	_("End"),
	_("Artist"),
	_("Title"),
	_("Location"),
	_("Event"),
	_("Sequence"),
	_("Bank"),
	_("Broadcast public name"),
)
FIELDS = ("start", "end", "artist", "title", "location", "event", "sequence", "bank")
"""Les colonnes du CSV de la simulation montrées dans la table, dans l'ordre de COLONNES, avant le nom public diffusé,
que la table déduit de l'artiste et du titre."""
FORMATS = {
	_("CSV spreadsheet (*.csv)"): ".csv",
	_("PLS playlist (*.pls)"): ".pls",
	_("HTML page (*.html)"): ".html",
}
"""Filtres du sélecteur d'export, et l'extension de la sortie que chacun enregistre."""
ANOMALY_PREFIX = _("simulation: ")
PROMPTS = _("Set the period, then click on “Simulate”.")
ONGOING = _("Computation in progress")
NOT_STARTED = -1
"""Le code de sortie d'un programme qui n'a pas démarré."""
STOP_DELAY = 3000
"""Millisecondes laissées au programme en cours pour s'arrêter, à la fermeture de l'onglet."""
INVALID_PERIOD = _("The end must follow the start.")


def simulation_command(configuration: Path | None, module: str = "machincast.player") -> list[str]:
	"""Machin player, ou l'export en son d'une simulation, lancé par le Python de l'interface, avec la même configuration
	qu'elle."""
	command = [sys.executable, "-m", module]
	if configuration is not None:
		command += ["--config", str(configuration.expanduser().absolute())]
	return command


def report(plays: int, anomalies: int, shown: int) -> str:
	"""shown : ceux que gardent les filtres."""
	play_text = _("No play")
	if plays > 0:
		play_text = counted("{count} play", "{count} plays", plays)
	if shown < plays:
		play_text = ngettext("{count} play out of {total}", "{count} plays out of {total}", shown).format(
			count=shown, total=plays
		)
	anomaly_text = _("no alert nor incident")
	if anomalies > 0:
		anomaly_text = counted("{count} alert or incident", "{count} alerts or incidents", anomalies)
	return _("{play_text}, {anomaly_text}. Nothing was written to the database.").format(
		play_text=play_text, anomaly_text=anomaly_text
	)


def _instant(editing: QDateTimeEdit) -> datetime:
	"""L'instant réglé, en heure du poste."""
	moment = editing.dateTime().toPython()
	assert isinstance(moment, datetime)
	return moment.astimezone()


def _messages(process: QProcess) -> list[str]:
	"""Ce que le programme a écrit sur sa sortie d'erreur. Chaque message commence par son horodatage (machincast.log) ; un
	message peut tenir sur plusieurs lignes, dont seule la première est gardée."""
	errors = bytes(process.readAllStandardError().data()).decode("utf-8", errors="replace").splitlines()
	return [TIMESTAMP.sub("", line) for line in errors if TIMESTAMP.match(line)]


def _reason(messages: list[str]) -> str:
	"""Pourquoi le programme a échoué : son dernier message."""
	if messages == []:
		return _("Machin player stopped without saying anything")
	return messages[-1]


class Computation(ProgressFrame):
	"""L'encadré posé sur la table pendant une simulation, ou son export en son, et la barre qui en montre la progression."""

	def __init__(self, parent: QWidget) -> None:
		super().__init__(ONGOING, parent)
		self.cancel = QPushButton(_("Cancel the export"), self)
		cast(QVBoxLayout, self.layout()).addWidget(self.cancel)

	def begin(self, caption: str, *, cancellable: bool) -> None:
		self.caption.setText(caption)
		self.cancel.setVisible(cancellable)
		self.bar.setValue(0)

	def follow(self, process: QProcess) -> None:
		"""Machin player écrit la part simulée de la période, en pour cent, une ligne à chaque changement."""
		while process.canReadLine():
			percent = bytes(process.readLine().data()).strip()
			if percent.isdigit():
				self.bar.setValue(int(percent))


class SimulationScreen(QWidget):
	finished = Signal()
	"""La simulation lancée s'est terminée, réussie ou non."""

	def __init__(
		self,
		clock: Clock,
		configuration: Path | None,
		repository: SimulatedEventsRepository,
		searches: SearchRepository,
		parent: QWidget | None = None,
	) -> None:
		"""repository : pour retrouver l'événement de chaque passage et lui donner sa couleur, si un plugin en donne
		une (https://github.com/dascritch/machincast/issues/858), et son sonore. searches : pour les filtres sur les
		sonores (machincast.interface.answering_sounds)."""
		super().__init__(parent)
		self.configuration = configuration
		self.repository = repository
		self.searches = searches
		self.temporary = Path(tempfile.mkdtemp(prefix="machincast-simulation-"))
		"""Répertoire des sorties de la simulation, effacé à la fermeture de l'onglet."""
		self.process: QProcess | None = None
		self.cancelled = False
		"""Le programme en cours a été arrêté à la demande de l'utilisateur, ou à la fermeture de l'onglet."""
		self.launched_list = 0
		"""Simulations lancées depuis l'ouverture de l'onglet."""
		self.period: tuple[datetime, datetime] | None = None
		"""Période de la dernière simulation réussie, celle qu'on exporte."""
		arrangement = QVBoxLayout(self)
		setting = QHBoxLayout()
		# Les champs sont à la minute : les secondes de l'horloge tombent.
		start = clock.now().astimezone()
		self.start = self._editing(start)
		self.end = self._editing(start + PERIOD)
		setting.addWidget(QLabel(_("From"), self))
		setting.addWidget(self.start)
		setting.addWidget(QLabel(_("to"), self))
		setting.addWidget(self.end)
		self.simulate = QPushButton(_("Simulate"), self)
		self.simulate.setToolTip(
			_("Machin player simulates the broadcast of the period, without sound and without writing to the database")
		)
		self.simulate.clicked.connect(self.launch)
		setting.addWidget(self.simulate)
		self.export = QPushButton(_("Export…"), self)
		self.export.setToolTip(_("Saves the result as .csv, .pls or .html, or its sound as .ogg, .mp3 or .m4a"))
		self.export.setEnabled(False)
		self.export.clicked.connect(self._export)
		setting.addWidget(self.export)
		setting.addStretch()
		arrangement.addLayout(setting)
		self.count = QLabel(PROMPTS, self)
		self.count.setWordWrap(True)
		self.filter_ = QLineEdit(self)
		self.filter_.setObjectName("filter_simulation")
		self.filter_.setPlaceholderText(_("Filter…"))
		self.filter_.setClearButtonEnabled(True)
		self.filter_.setToolTip(_("The plays of which a column contains this text, whatever the case and the accents"))
		said = QHBoxLayout()
		said.addWidget(self.filter_, 1)
		said.addWidget(self.count, 1)
		arrangement.addLayout(said)
		self.model = QStandardItemModel(0, len(COLUMNS), self)
		self.model.setHorizontalHeaderLabels(list(COLUMNS))
		self.table = QTableView(self)
		self.table.setObjectName("plays")
		self.plays = SimulatedPlays(self)
		self.plays.setSourceModel(self.model)
		self.table.setModel(self.plays)
		self.table.setItemDelegate(EventStripe(self.table))
		self.table.setAlternatingRowColors(True)
		self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
		self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
		self.table.verticalHeader().hide()
		self.table.horizontalHeader().setStretchLastSection(True)
		self.columns = Columns(self.table, "simulation")
		self.filters = TableFilters(self.filter_, self.columns, self._cell_filters, self, "simulation")
		self.filter_.textChanged.connect(self._sift)
		self.filters.changed.connect(self._sift)
		arrangement.addWidget(self.filters.bar)
		self.computation = Computation(self)
		self.computation.cancel.clicked.connect(self._cancel)
		results = QGridLayout()
		results.addWidget(self.table, 0, 0)
		results.addWidget(self.computation, 0, 0, Qt.AlignmentFlag.AlignCenter)
		arrangement.addLayout(results, 1)
		self.anomalies = QListWidget(self)
		self.anomalies.setObjectName("anomalies")
		self.anomalies.setAlternatingRowColors(True)
		self.anomalies.setToolTip(_("Alerts and incidents of the simulation"))
		self.anomalies.setMaximumHeight(120)
		self.anomalies.hide()
		arrangement.addWidget(self.anomalies)
		# Le résultat et ses anomalies se partagent l'onglet : chacun s'agrandit
		# (https://github.com/dascritch/machincast/issues/1032).
		scrolling.Scrolling(self)
		scrolling.prepare(self)

	def _editing(self, instant: datetime) -> QDateTimeEdit:
		local = instant.astimezone()
		moment = QDateTime(QDate(local.year, local.month, local.day), QTime(local.hour, local.minute))
		editing = QDateTimeEdit(moment, self)
		editing.setDisplayFormat(DATE_FORMAT)
		editing.setCalendarPopup(True)
		return editing

	def ongoing(self) -> bool:
		return self.process is not None

	def refresh(self) -> None:
		"""Rien à relire : le résultat est celui de la dernière simulation, que seul « Simuler » relance ; seules les
		colonnes d'un genre que la base ne justifie pas se cachent (kinds)."""
		self.columns.absent(kinds.read(self.repository).missing(FIELDS))

	def launch(self) -> None:
		"""Lance Machin player en simulation sur la période choisie, dans un processus dont la sortie remplit l'écran."""
		start, end = _instant(self.start), _instant(self.end)
		if end <= start:
			self.count.setText(INVALID_PERIOD)
			return
		self._empty()
		command = simulation_command(self.configuration)
		command += [
			"--simulation",
			start.isoformat(timespec="minutes"),
			end.isoformat(timespec="minutes"),
			"--directory",
			str(self.temporary),
			"--name",
			NAME,
			"--temporary",
			"--progress",
		]
		self.launched_list += 1
		self.count.clear()
		log.info(
			_("simulation from {start} to {end}").format(
				start=start.isoformat(timespec="minutes"), end=end.isoformat(timespec="minutes")
			)
		)
		self.computation.begin(ONGOING, cancellable=False)
		self._run(command, partial(self._simulated, (start, end)))

	def _run(self, command: list[str], done: Callable[[int, list[str]], None]) -> None:
		"""Lance ce programme sous l'encadré. done reçoit, à sa fin, son code de sortie et ses messages."""
		program, *arguments = command
		process = QProcess(self)
		process.readyReadStandardOutput.connect(lambda: self.computation.follow(process))
		process.finished.connect(lambda code, _status: self._end(process, partial(done, code, _messages(process))))
		process.errorOccurred.connect(lambda error: self._fail(process, error, done))
		self.process = process
		self.cancelled = False
		self._show_computation(shown=True)
		process.start(program, arguments)

	def _empty(self) -> None:
		self.period = None
		self.export.setEnabled(False)
		self.model.setRowCount(0)
		self.plays.rows.clear()
		self.anomalies.clear()
		self.anomalies.hide()
		for old in self.temporary.glob(f"{NAME}.*"):
			# fichier de MachinCast : une sortie de la simulation précédente, dans le répertoire temporaire de l'onglet.
			old.unlink()

	def _fail(self, process: QProcess, error: QProcess.ProcessError, done: Callable[[int, list[str]], None]) -> None:
		"""Un programme qui ne démarre pas ne finit jamais : finished n'est pas émis."""
		if error == QProcess.ProcessError.FailedToStart:
			self._end(process, partial(done, NOT_STARTED, [process.errorString()]))

	def _show_computation(self, *, shown: bool) -> None:
		"""Tant que la simulation ou son export tourne, la table est grisée sous l'encadré, et rien d'autre ne se lance."""
		self.simulate.setEnabled(not shown)
		self.export.setEnabled((not shown) and (self.period is not None))
		self.table.setEnabled(not shown)
		self.computation.setVisible(shown)

	def _end(self, process: QProcess, done: Callable[[], None]) -> None:
		self.process = None
		self._show_computation(shown=False)
		process.deleteLater()
		done()
		self.finished.emit()

	def _simulated(self, period: tuple[datetime, datetime], code: int, messages: list[str]) -> None:
		path = self.temporary / f"{NAME}.csv"
		if (code != 0) or (not path.exists()):
			self.count.setText(_("Simulation impossible: {reason}").format(reason=_reason(messages)))
			return
		anomalies = [line.split(ANOMALY_PREFIX, 1)[1] for line in messages if ANOMALY_PREFIX in line]
		self._read(path)
		self.anomalies.addItems(anomalies)
		self.anomalies.setVisible(bool(anomalies))
		self.period = period
		self._count()
		self.export.setEnabled(True)

	def _read(self, path: Path) -> int:
		"""Les passages du CSV : l'artiste et le titre sont toujours les vrais, même masqués au public ; le nom public
		diffusé est sa colonne public_text (https://github.com/dascritch/machincast/issues/858,
		https://github.com/dascritch/machincast/issues/878)."""
		# Une base injoignable laisse les passages sans couleur.
		events: dict[str, int] = read_or({}, self.repository.events_by_name, _("events"))
		with path.open(encoding="utf-8-sig", newline="") as file:
			for line in csv.DictReader(file, delimiter=";"):
				self.plays.rows.append(line)
				field_list = []
				for field in FIELDS:
					field_list.append(QStandardItem(line[field]))
				field_list.append(QStandardItem(line["public_text"]))
				banked(field_list[BANK_COLUMN], line["bank"])
				identifier = events.get(line["event"])
				if identifier is not None:
					field_list[EVENT_COLUMN].setData(("event", identifier, line["event"]), ITEM)
				self.model.appendRow(field_list)
		locations = {row["location"] for row in self.plays.rows}
		self.plays.sounds = read_or({}, partial(self.repository.sounds_by_location, sorted(locations)), _("sounds"))
		self._sift()
		return self.model.rowCount()

	def _sift(self) -> None:
		sieve = answering_sounds.sieve(self.searches, self.filters.filters, self.plays.sounds.values())
		self.plays.sift(self.filter_.text(), sieve)
		self._count()

	def _count(self) -> None:
		"""Avant une simulation, et après une qui n'a pas abouti, le compte garde ce qu'il dit."""
		if self.period is not None:
			self.count.setText(report(self.model.rowCount(), self.anomalies.count(), self.plays.rowCount()))

	def _cell_filters(self, index: QModelIndex) -> list[Filter]:
		"""Ce que filtrerait une cellule : son artiste, son titre, son dossier, son événement, sa séquence, sa banque, ou,
		pour son nom public, qu'il soit masqué."""
		row = self.plays.row(index)
		key = (*FIELDS, "public")[index.column()]
		return {**of_play(row), "location": directory(row["location"])}.get(key, [])

	def _output(self, extension: str) -> bytes:
		"""La sortie de Machin player, ou la même pour les seuls passages montrés."""
		if self.plays.rowCount() == self.model.rowCount():
			return (self.temporary / f"{NAME}{extension}").read_bytes()
		assert self.period is not None
		anomalies = [self.anomalies.item(row).text() for row in range(self.anomalies.count())]
		return self.plays.outputs(anomalies, self.period)[extension].encode()

	def _in_format(self, format_: TableFormat) -> bytes:
		"""La table affichée, pour le tableur d'un plugin (https://github.com/dascritch/machincast/issues/391)."""
		return format_.write(self.columns.table())

	def _export(self) -> None:
		assert self.period is not None
		offers = f"{default_name(*self.period)}.csv"
		formats: dict[str, tuple[str, Callable[[], bytes]]] = {}
		for filter_, extension in FORMATS.items():
			formats[filter_] = (extension, partial(self._output, extension))
		for filter_, format_ in offered(self).items():
			formats[filter_] = (format_.extension, partial(self._in_format, format_))
		choice = dialogs.choose_export(self, offers, [*formats, *simulation_sound.FORMATS])
		if choice is None:
			return
		path, filter_ = choice
		if filter_ in simulation_sound.FORMATS:
			self._export_sound(with_extension(path, simulation_sound.FORMATS[filter_]))
			return
		extension, read = formats[filter_]
		destination = with_extension(path, extension)
		try:
			save(destination, read())
		except OSError as error:
			self._announce(_("Export impossible: {error}").format(error=error))
			return
		self._announce(_("Simulation exported to {destination}.").format(destination=destination))

	def _export_sound(self, destination: Path) -> None:
		"""Le son de toute la période, même filtrée, dans un processus à part
		(https://github.com/dascritch/machincast/issues/107)."""
		source = self.temporary / f"{NAME}.json"
		rate = simulation_sound.ask_rate(self, montage.read(source.read_text(encoding="utf-8")), destination)
		if rate is None:
			return
		command = simulation_command(self.configuration, simulation_sound.MODULE)
		command += [str(source), str(destination), "--rate", str(rate)]
		self.computation.begin(_("Export to {name}").format(name=destination.name), cancellable=True)
		self._run(command, partial(self._exported, destination))

	def _exported(self, destination: Path, code: int, messages: list[str]) -> None:
		if (self.cancelled) and (code != 0):
			self._announce(_("Export cancelled: {destination} was not created.").format(destination=destination))
			return
		if code != 0:
			dialogs.inform(self, simulation_sound.TITLE, _reason(messages))
			return
		size = display.size(destination.stat().st_size)
		self._announce(_("Simulation exported to {destination}, {size}.").format(destination=destination, size=size))
		# Les sonores illisibles : une information ne va pas sur la sortie d'erreur.
		if messages != []:
			dialogs.inform(self, simulation_sound.TITLE, "\n".join(messages))

	def _cancel(self) -> None:
		"""Arrête le programme en cours, qui efface ce qu'il n'a pas fini."""
		if self.process is not None:
			self.cancelled = True
			self.process.terminate()

	def _announce(self, text: str) -> None:
		window = self.window()
		bar = getattr(window, "statusBar", None)
		if bar is not None:
			bar().showMessage(text)

	def shut_down(self) -> None:
		"""Arrête la simulation ou l'export en cours, puis efface le répertoire temporaire de l'onglet."""
		process = self.process
		if process is not None:
			self._cancel()
			if not process.waitForFinished(STOP_DELAY):
				process.kill()
				process.waitForFinished()
		# fichier de MachinCast : le répertoire temporaire de l'onglet, et les sorties de ses simulations.
		shutil.rmtree(self.temporary, ignore_errors=True)
