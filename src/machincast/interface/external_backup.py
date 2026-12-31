"""« Sauvegarder sur un support externe… », du menu « Maintenance » (https://github.com/dascritch/machincast/issues/828).

La fenêtre propose les supports montés sous /media ou /run/media, où le bureau monte une clé USB ou un disque, et relit
cette liste tant qu'elle est ouverte. « Sauvegarder » lance Machin backup-db --external (machincast.external_backup) sur
le support choisi. Fermer la fenêtre n'arrête pas une sauvegarde lancée : la barre d'état en dit la fin.

MachinCast ne copie aucun fichier sonore : la fenêtre dit quels répertoires copier soi-même.
"""

import itertools
import os
import shutil
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtGui import QHideEvent, QShowEvent
from PySide6.QtWidgets import QComboBox, QDialog, QHBoxLayout, QLabel, QListWidget, QPushButton, QVBoxLayout, QWidget

from machincast.i18n import _
from machincast.interface import control, dialogs, display, scrolling
from machincast.interface.disk_space import Mount
from machincast.interface.maintenance_repository import ExternalBackupRepository, IndexedDirectory
from machincast.interface.reading import read_or

TITLE = _("Back up to an external medium")
KIND = control.ExportKind(
	"--external",
	_("Backup in progress on {directory}: do not unplug the medium."),
	_("Backup done. Eject the medium, then keep it in a safe place, away from the studio."),
	_("External backup impossible: {error}"),
)
CONTENT = _(
	"A new directory of the medium receives the database, the parameters file and the “Your installation” document:"
	" everything needed to reinstall MachinCast on another computer, apart from your sounds."
)
SOUNDS = _("MachinCast never writes a sound file. Copy these directories yourself; a double click opens them.")
PASSWORDS = _("⚠️ The medium will hold the passwords of your services. Whoever finds it can read them.")
NO_MEDIUM = _("No external medium: plug in a USB key or a disk, and open it in the file manager.")
MEDIUM = _("{name} — {free} free")
NEEDED = _("Space needed: about {size}")
UNKNOWN_SIZE = _("Space needed: unknown, the database does not answer")
TOO_SMALL = _("Not enough space on this medium.")
CANCEL = _("Cancel the backup")
CLOSE = _("Close")
START = _("Back up")
ROOTS = (Path("/media"), Path("/run/media"))
"""Où le bureau monte les supports : /media/<compte>/<nom>, ou /run/media/<compte>/<nom>."""
OPENING_WIDTH = 620
"""Pixels de la fenêtre à son ouverture, au moins."""
POLL = 2000
"""Millisecondes entre deux relectures des supports."""


def _writable_mount(path: Path) -> bool:
	return (os.path.ismount(path)) and (os.access(path, os.W_OK))


def _measured(path: Path) -> Mount:
	usage = shutil.disk_usage(path)
	return Mount(path, usage.free, usage.total)


def media() -> list[Mount]:
	"""Les supports montés, où le compte peut écrire, par chemin."""
	paths = itertools.chain.from_iterable([*root.glob("*"), *root.glob("*/*")] for root in ROOTS)
	return [_measured(path) for path in sorted(paths) if _writable_mount(path)]


class ExternalBackupWindow(QDialog):
	def __init__(
		self,
		repository: ExternalBackupRepository,
		export: control.Export,
		configuration: Path | None,
		parent: QWidget | None = None,
	) -> None:
		super().__init__(parent)
		self.setWindowTitle(TITLE)
		self.export = export
		self.configuration = configuration
		unread: tuple[int, list[IndexedDirectory]] = (0, [])
		self.needed, directories = read_or(
			unread, lambda: (repository.database_size(), repository.directories()), _("bank directories")
		)
		"""Les octets de la base, zéro si elle ne répond pas."""
		self.mounts: list[Mount] = []
		self.medium = QComboBox(self)
		self.problem = self._text("")
		"""Pourquoi la sauvegarde ne peut pas se lancer sur le support choisi."""
		self.progress = self._text("")
		"""Où en est la sauvegarde lancée d'ici."""
		self.cancel = QPushButton(CANCEL, self)
		self.start = QPushButton(START, self)
		self.start.setDefault(True)
		self.directories = QListWidget(self)
		self.directories.addItems(sorted({str(directory) for directory, _bank in directories}))
		self.directories.itemDoubleClicked.connect(lambda item: dialogs.open_folder(Path(item.text())))
		self._layout()
		self.medium.currentIndexChanged.connect(self._show_state)
		self.cancel.clicked.connect(self.reject)
		self.start.clicked.connect(self._start)
		self.export.finished.connect(self._finished)
		scrolling.Fitted(self, OPENING_WIDTH)
		self.timer = QTimer(self)
		self.timer.setInterval(POLL)
		self.timer.timeout.connect(self.reread)
		self._show_state()
		self.reread()

	def _layout(self) -> None:
		arrangement = QVBoxLayout(self)
		arrangement.addWidget(self._text(CONTENT))
		arrangement.addWidget(self.medium)
		arrangement.addWidget(self._text(self._space()))
		arrangement.addWidget(self._text(PASSWORDS))
		arrangement.addWidget(self._text(SOUNDS))
		arrangement.addWidget(self.directories, 1)
		arrangement.addWidget(self.problem)
		arrangement.addWidget(self.progress)
		buttons = QHBoxLayout()
		buttons.addStretch()
		buttons.addWidget(self.cancel)
		buttons.addWidget(self.start)
		arrangement.addLayout(buttons)

	def _text(self, text: str) -> QLabel:
		label = QLabel(text, self)
		label.setWordWrap(True)
		return label

	def _space(self) -> str:
		if self.needed == 0:
			return UNKNOWN_SIZE
		return NEEDED.format(size=display.size(self.needed))

	def showEvent(self, event: QShowEvent) -> None:
		self.timer.start()
		super().showEvent(event)

	def hideEvent(self, event: QHideEvent) -> None:
		self.timer.stop()
		super().hideEvent(event)

	def reread(self) -> None:
		"""Les supports montés, leur place libre ; celui qui est choisi le reste."""
		found = media()
		if found == self.mounts:
			return
		chosen = self.medium.currentData()
		self.mounts = found
		self.medium.clear()
		for mount in found:
			self.medium.addItem(MEDIUM.format(name=mount.path.name, free=display.size(mount.free)), str(mount.path))
		self.medium.setCurrentIndex(max(self.medium.findData(chosen), self.medium.currentIndex()))

	def _refusal(self) -> str:
		index = self.medium.currentIndex()
		if index < 0:
			return NO_MEDIUM
		if self.mounts[index].free < self.needed:
			return TOO_SMALL
		return ""

	def _show_state(self) -> None:
		refusal = self._refusal()
		self.problem.setText(refusal)
		self.start.setEnabled((refusal == "") and (not self.export.running()))

	def _start(self) -> None:
		self.progress.setText(self.export.start(self.configuration, Path(self.medium.currentData())))
		self.cancel.setText(CLOSE)
		self._show_state()

	def _finished(self, text: str) -> None:
		self.progress.setText(text)
		self._show_state()
