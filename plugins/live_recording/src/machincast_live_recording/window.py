"""La fenêtre de l'enregistrement du direct, dans Machin interface (https://github.com/dascritch/machincast/issues/733), menu
« Plugins » (point « interface.plugin_window ») : ce qui s'enregistre, où, et dans quel format."""

import shutil
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
	QComboBox,
	QFileDialog,
	QFormLayout,
	QHBoxLayout,
	QLabel,
	QLineEdit,
	QListWidget,
	QListWidgetItem,
	QPushButton,
	QVBoxLayout,
	QWidget,
)

from machincast.interface import display
from machincast.plugins.repository import Opener, Unreachable
from machincast.protection import bank_holding
from machincast.shared.cast_orders import NotDone
from machincast.shared.sound_formats import RATES
from machincast_live_recording.recordings import FLAC, FORMATS, Settings, Source
from machincast_live_recording.recordings_repository import RecordingsRepository
from machincast_live_recording.texts import t

type Ask = Callable[[Mapping[str, Any]], dict[str, Any]]
"""Commande un ordre à Machin cast, et rend sa réponse ; lève NotDone."""
LABELS = {FLAC: "FLAC, lossless", ".ogg": "Ogg Vorbis", ".mp3": "MP3"}


class RecordingSettings(QWidget):
	def __init__(self, open_recordings: Opener[RecordingsRepository], ask: Ask, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.setObjectName("live_recording")
		self.open_recordings = open_recordings
		self.ask = ask
		self.message = QLabel(
			t(
				"Each checked source is recorded from its own sound, without the processing of the antenna, as long as it"
				" is on air. Each time makes a new file."
			)
		)
		self.message.setObjectName("message")
		self.message.setWordWrap(True)
		self.sources = QListWidget()
		self.sources.setObjectName("sources")
		self.directory = QLineEdit()
		self.directory.setObjectName("directory")
		self.choose = QPushButton(t("Choose…"))
		self.choose.setObjectName("choose_directory")
		self.format = QComboBox()
		self.format.setObjectName("format")
		for extension in FORMATS:
			self.format.addItem(t(LABELS[extension]), extension)
		self.rate = QComboBox()
		self.rate.setObjectName("rate")
		for rate in RATES:
			self.rate.addItem(t("{rate} kb/s on average").format(rate=rate), rate)
		self.estimate = QLabel()
		self.estimate.setObjectName("estimate")
		self.save_button = QPushButton(t("Save"))
		self.save_button.setObjectName("save")
		self._arrange()
		self._read()
		self._estimate()
		# « Enregistrer » n'est disponible qu'une fois un réglage changé (https://github.com/dascritch/machincast/issues/959).
		self.save_button.setEnabled(False)
		for changed in (
			self.sources.itemChanged,
			self.directory.textChanged,
			self.format.currentIndexChanged,
			self.rate.currentIndexChanged,
		):
			changed.connect(self._changed)
		self.choose.clicked.connect(self._choose)
		self.save_button.clicked.connect(self.save)

	def _arrange(self) -> None:
		place = QHBoxLayout()
		place.addWidget(self.directory, 1)
		place.addWidget(self.choose)
		form = QFormLayout()
		form.addRow(t("Sources to record"), self.sources)
		form.addRow(t("Directory"), place)
		form.addRow(t("Format"), self.format)
		form.addRow(t("Quality"), self.rate)
		form.addRow(t("Estimated size"), self.estimate)
		end = QHBoxLayout()
		end.addStretch()
		end.addWidget(self.save_button)
		layout = QVBoxLayout(self)
		layout.addWidget(self.message)
		layout.addLayout(form)
		layout.addLayout(end)

	def _read(self) -> None:
		try:
			with self.open_recordings() as repository:
				settings, sources = repository.settings(), repository.sources()
		except Unreachable as error:
			self.message.setText(t("The settings cannot be read: {error}").format(error=error))
			self.setEnabled(False)
			return
		for source in sources:
			self._offer(source, checked=source.identifier in settings.feeds)
		self.directory.setText(settings.directory)
		self.format.setCurrentIndex(FORMATS.index(settings.extension))
		self.rate.setCurrentIndex(RATES.index(settings.rate))

	def _offer(self, source: Source, *, checked: bool) -> None:
		item = QListWidgetItem(source.name, self.sources)
		item.setData(Qt.ItemDataRole.UserRole, source.identifier)
		item.setCheckState({True: Qt.CheckState.Checked, False: Qt.CheckState.Unchecked}[checked])
		if source.protected:
			item.setText(t("{name} (with a password: cannot be recorded)").format(name=source.name))
			item.setCheckState(Qt.CheckState.Unchecked)
			item.setFlags(Qt.ItemFlag.NoItemFlags)

	def settings(self) -> Settings:
		"""Les réglages que la fenêtre montre."""
		items = [self.sources.item(row) for row in range(self.sources.count())]
		feeds = [item.data(Qt.ItemDataRole.UserRole) for item in items if item.checkState() == Qt.CheckState.Checked]
		directory = self.directory.text().strip()
		return Settings(tuple(feeds), directory, self.format.currentData(), self.rate.currentData())

	def _changed(self) -> None:
		self.save_button.setEnabled(True)
		self._estimate()

	def _estimate(self) -> None:
		"""La taille d'une heure, et la place libre, si le répertoire existe."""
		settings = self.settings()
		self.rate.setEnabled(settings.extension != FLAC)
		said = t("{size} per hour").format(size=display.size(settings.hourly_size()))
		if (settings.directory != "") and (Path(settings.directory).is_dir()):
			free = display.size(shutil.disk_usage(settings.directory).free)
			said = t("{size} per hour, for {free} free").format(size=display.size(settings.hourly_size()), free=free)
		self.estimate.setText(said)

	def _choose(self) -> None:
		found = QFileDialog.getExistingDirectory(self, t("Where to record"), self.directory.text())
		if found != "":
			self.directory.setText(found)

	def _problem(self, settings: Settings, banks: list[Path]) -> str:
		"""Pourquoi ces réglages ne s'enregistrent pas ; vide s'ils sont bons. Machin cast arrêté ne peut rien dire du
		répertoire : il le dira au premier enregistrement."""
		if settings.feeds == ():
			return ""
		if not Path(settings.directory).is_absolute():
			return t("Choose the directory of the recordings.")
		bank = bank_holding(Path(settings.directory), banks)
		if bank is not None:
			return t("{bank} is the directory of a bank: MachinCast never writes there.").format(bank=bank)
		try:
			return str(self.ask({"directory": settings.directory})["problem"])
		except NotDone:
			return ""

	def save(self) -> None:
		settings = self.settings()
		try:
			with self.open_recordings() as repository:
				problem = self._problem(settings, [Path(bank) for bank in repository.bank_directories()])
				if problem == "":
					repository.write_settings(settings)
		except Unreachable as error:
			problem = t("The settings cannot be saved: {error}").format(error=error)
		if problem != "":
			self.message.setText(problem)
			return
		self.window().close()
