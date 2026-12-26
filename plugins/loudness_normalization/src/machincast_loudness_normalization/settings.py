"""Les réglages de la normalisation du niveau, dans la fenêtre du plugin, menu « Plugins » de Machin interface
(https://github.com/dascritch/machincast/issues/43, point « interface.plugin_window »,
https://github.com/dascritch/machincast/issues/587).

La sonie visée, en LUFS, et le plafond de crête, en dBFS, chacun par un curseur, au demi-décibel ; la sonie visée a sa
case : décochée, c'est le « maximum de dynamique », la crête de chaque sonore portée au plafond. Une liste de
préréglages les remplit (https://github.com/dascritch/machincast/issues/677) : UER/EBU R128, sonie −23 LUFS et
plafond −1 dBFS, ou « maximum de dynamique », crête au plafond de −1 dBFS ; des réglages qui s'en écartent sont
« Personnalisé ». Une banque peut avoir les siens, dans sa fiche (machincast_loudness_normalization.bank_section). « Enregistrer » les écrit dans la section
[plugins.loudness_normalization] du fichier de configuration, qui garde ses commentaires et ses autres sections : la
fiche d'un sonore les prend aussitôt, Machin player et Machin indexer à leur prochain démarrage.
"""

import functools
from pathlib import Path
from typing import Any

import tomlkit
from PySide6.QtCore import QThreadPool
from PySide6.QtWidgets import (
	QCheckBox,
	QComboBox,
	QFormLayout,
	QHBoxLayout,
	QLabel,
	QMainWindow,
	QProgressBar,
	QPushButton,
	QVBoxLayout,
	QWidget,
)

from machincast import created_files
from machincast.plugins.repository import Opener
from machincast_loudness_normalization import regain
from machincast_loudness_normalization.levels_repository import LevelsRepository
from machincast_loudness_normalization.rule import (
	EBU_TARGET,
	HIGHEST_CEILING,
	HIGHEST_TARGET,
	KEY,
	LOWEST_CEILING,
	LOWEST_TARGET,
	Current,
	Settings,
	as_section,
	read_settings,
)
from machincast_loudness_normalization.slider import LevelSlider
from machincast_loudness_normalization.texts import t

WIDTH = 60
"""La largeur de la fenêtre, en caractères : ses textes s'y lisent sans se tasser."""
PRESETS = (
	(t("EBU R128: loudness −23 LUFS, ceiling −1 dBFS"), Settings(EBU_TARGET, -1.0)),
	(t("Maximum dynamics: peak at the ceiling of −1 dBFS, no target loudness"), Settings(None, -1.0)),
)
"""Les préréglages, leur texte et leurs réglages (https://github.com/dascritch/machincast/issues/677)."""
CUSTOM = t("Custom")


def write_section(path: Path, section: dict[str, Any]) -> None:
	"""La section [plugins.loudness_normalization] du fichier, remplacée ; le reste du fichier reste tel quel."""
	document = tomlkit.parse(path.read_text(encoding="utf-8"))
	if "plugins" not in document:
		document.add("plugins", tomlkit.table())
	plugins = document["plugins"]
	assert isinstance(plugins, tomlkit.items.Table)
	table = tomlkit.table()
	for key, value in section.items():
		table[key] = value
	plugins[KEY] = table
	created_files.write_text(path, tomlkit.dumps(document))


class LevelSettings(QWidget):
	def __init__(
		self,
		path: Path,
		current: Current,
		open_levels: Opener[LevelsRepository],
		parent: QWidget | None = None,
	) -> None:
		"""path est le fichier de configuration, où s'écrivent les réglages."""
		super().__init__(parent)
		self.open_levels = open_levels
		self.setObjectName(KEY)
		self.path = path
		self.current = current
		self.message = QLabel(
			t(
				"The loudness of each sound is brought to the target by the gain of Machin player, never beyond the peak"
				" ceiling. Machin player and Machin indexer take these settings at their next start."
			),
			self,
		)
		self.message.setObjectName("message")
		self.message.setWordWrap(True)
		self.setMinimumWidth(self.fontMetrics().averageCharWidth() * WIDTH)
		self.preset = QComboBox(self)
		self.preset.setObjectName("preset")
		for text, _settings in PRESETS:
			self.preset.addItem(text)
		self.preset.addItem(CUSTOM)
		self.has_target = QCheckBox(t("Target loudness"), self)
		self.has_target.setObjectName("has_target")
		self.has_target.setToolTip(
			t("Unticked: the peak of each sound is brought to the ceiling, the maximum dynamics")
		)
		self.target = LevelSlider(LOWEST_TARGET, HIGHEST_TARGET, t(" LUFS"), self)
		self.target.setObjectName("target")
		self.ceiling = LevelSlider(LOWEST_CEILING, HIGHEST_CEILING, t(" dBFS"), self)
		self.ceiling.setObjectName("ceiling")
		self.show_settings((current.settings) or (Settings()))
		self.preset.activated.connect(self._choose_preset)
		self.has_target.toggled.connect(self.target.setEnabled)
		for signal in (self.has_target.toggled, self.target.valueChanged, self.ceiling.valueChanged):
			signal.connect(self._show_preset)
		self.save_button = QPushButton(t("Save"), self)
		self.save_button.setObjectName("save")
		self.save_button.clicked.connect(self.save)
		self.save_button.setEnabled(False)
		for signal in (self.has_target.toggled, self.target.valueChanged, self.ceiling.valueChanged):
			signal.connect(self._modified)
		self.progress_label = QLabel(t("Changes in the settings of the Sounds"), self)
		self.progress_label.setObjectName("progress_label")
		self.progress = QProgressBar(self)
		self.progress.setObjectName("progress")
		self._updating = False
		self._show_progress(visible=False)
		layout = QVBoxLayout(self)
		layout.addWidget(self.message)
		form = QFormLayout()
		form.addRow(t("Preset"), self.preset)
		form.addRow(self.has_target, self.target)
		form.addRow(t("Peak ceiling"), self.ceiling)
		layout.addLayout(form)
		layout.addWidget(self.progress_label)
		layout.addWidget(self.progress)
		end = QHBoxLayout()
		end.addStretch()
		end.addWidget(self.save_button)
		layout.addLayout(end)

	def show_settings(self, settings: Settings) -> None:
		"""Les réglages dans les champs ; sans sonie visée, le curseur grisé garde la sienne, ou celle de l'UER."""
		self.has_target.setChecked(settings.target is not None)
		self.target.setEnabled(settings.target is not None)
		if settings.target is not None:
			self.target.setValue(settings.target)
		if (settings.target is None) and (self.target.value() == self.target.minimum()):
			self.target.setValue(EBU_TARGET)
		self.ceiling.setValue(settings.ceiling)
		self._show_preset()

	def shown(self) -> Settings:
		"""Les réglages tels que les champs les montrent."""
		target: float | None = None
		if self.has_target.isChecked():
			target = self.target.value()
		return Settings(target, self.ceiling.value())

	def _choose_preset(self, index: int) -> None:
		if index < len(PRESETS):
			self.show_settings(PRESETS[index][1])

	def _show_preset(self) -> None:
		"""Le préréglage que les champs suivent, sinon « Personnalisé »."""
		shown = self.shown()
		found = len(PRESETS)
		for index, (_text, settings) in enumerate(PRESETS):
			if settings == shown:
				found = index
		self.preset.setCurrentIndex(found)

	def is_updating(self) -> bool:
		"""La base est en cours de mise à jour : le gain rangé de chaque sonore suit les nouveaux réglages."""
		return self._updating

	def _show_progress(self, *, visible: bool) -> None:
		self.progress_label.setVisible(visible)
		self.progress.setVisible(visible)

	def _store_gains(self, settings: Settings) -> None:
		"""Le gain rangé de chaque sonore mesuré suit les nouveaux réglages (https://github.com/dascritch/machincast/issues/823),
		dans un fil de travail, par lots : la fenêtre en montre l'avancée et se ferme à la fin
		(https://github.com/dascritch/machincast/issues/959)."""
		self._updating = True
		self.save_button.setEnabled(False)
		self.progress.setRange(0, 1)
		self.progress.setValue(0)
		self._show_progress(visible=True)
		signals = regain.Signals(self)
		signals.advanced.connect(self._advanced)
		signals.finished.connect(self._finished)
		QThreadPool.globalInstance().start(functools.partial(regain.run, self.open_levels, settings, signals))

	def _modified(self) -> None:
		"""« Enregistrer » n'est disponible qu'une fois un réglage changé, et pas pendant la mise à jour."""
		self.save_button.setEnabled(not self._updating)

	def _advanced(self, done: int, total: int) -> None:
		self.progress.setMaximum(total)
		self.progress.setValue(done)

	def _finished(self, error: str) -> None:
		self._updating = False
		self._show_progress(visible=False)
		self.save_button.setEnabled(error != "")
		if error != "":
			self.message.setText(t("The gains cannot be updated: {error}").format(error=error))
			return
		saved = t("Saved. Restart the broadcast and the indexing for them to take these settings.")
		self.message.setText(saved)
		# La fenêtre se ferme : la barre d'état de la fenêtre principale garde le rappel du redémarrage.
		main = self.window().parentWidget()
		if isinstance(main, QMainWindow):
			main.statusBar().showMessage(saved)
		self.window().close()

	def save(self) -> bool:
		found = read_settings(as_section(self.shown()))
		if isinstance(found, str):
			self.message.setText(found)
			return False
		try:
			write_section(self.path, as_section(found))
		except (OSError, ValueError) as error:
			self.message.setText(t("The settings cannot be saved: {error}").format(error=error))
			return False
		self.current.settings = found
		self._store_gains(found)
		return True
