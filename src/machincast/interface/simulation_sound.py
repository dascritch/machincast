"""L'export d'une simulation en son, depuis l'onglet Simulation (https://github.com/dascritch/machincast/issues/107,
spec § 8.7) : le choix de la qualité, avec la taille qu'aura le fichier, puis la commande qui l'écrit.
"""

import shutil
from pathlib import Path

from PySide6.QtWidgets import QComboBox, QDialog, QFormLayout, QLabel, QVBoxLayout, QWidget

from machincast.i18n import _
from machincast.interface import dialogs, display
from machincast.shared.montage import Montage
from machincast.shared.sound_formats import DEFAULT_RATE, RATES, estimated_size

MODULE = "machincast.player.simulation_audio"
FORMATS = {
	_("Ogg Vorbis sound (*.ogg)"): ".ogg",
	_("MP3 sound (*.mp3)"): ".mp3",
	_("M4A sound, AAC (*.m4a)"): ".m4a",
}
"""Filtres du sélecteur d'export, et l'extension de chacun."""
TITLE = _("Export the sound of the simulation")


class QualityDialog(QDialog):
	"""Le débit moyen de l'export, et la taille estimée du fichier."""

	def __init__(self, parent: QWidget, played: Montage, destination: Path) -> None:
		super().__init__(parent)
		self.setWindowTitle(TITLE)
		self.duration = played.duration
		self.free = display.size(shutil.disk_usage(destination.parent).free)
		self.quality = QComboBox(self)
		self.quality.setObjectName("quality")
		for rate in RATES:
			self.quality.addItem(_("{rate} kb/s on average").format(rate=rate), rate)
		self.estimate = QLabel(self)
		self.estimate.setObjectName("size")
		self.quality.currentIndexChanged.connect(self._estimate)
		self.quality.setCurrentIndex(RATES.index(DEFAULT_RATE))
		fields = QFormLayout()
		fields.addRow(_("File"), QLabel(destination.name, self))
		fields.addRow(_("Duration"), QLabel(display.duration(self.duration), self))
		fields.addRow(_("Quality"), self.quality)
		fields.addRow(_("Estimated size"), self.estimate)
		arrangement = QVBoxLayout(self)
		arrangement.addLayout(fields)
		self.silent = QLabel(
			_(
				"{duration} of silence in place of the streams and audio inputs: a simulation does not capture them."
			).format(duration=display.duration(played.missing())),
			self,
		)
		self.silent.setWordWrap(True)
		self.silent.setVisible(bool(played.missing()))
		arrangement.addWidget(self.silent)
		arrangement.addWidget(dialogs.choice_buttons(self, TITLE))

	def rate(self) -> int:
		return int(self.quality.currentData())

	def _estimate(self) -> None:
		self.estimate.setText(
			_("{size}, for {free} free").format(
				size=display.size(estimated_size(self.duration, self.rate())), free=self.free
			)
		)


def ask_rate(parent: QWidget, played: Montage, destination: Path) -> int | None:
	"""Le débit moyen choisi, en kb/s ; None si l'export est abandonné."""
	window = QualityDialog(parent, played, destination)
	if window.exec() != QDialog.DialogCode.Accepted:
		return None
	return window.rate()
