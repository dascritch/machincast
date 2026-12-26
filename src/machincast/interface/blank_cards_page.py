"""L'onglet « Réglages par défaut » des préférences de l'interface (https://github.com/dascritch/machincast/issues/667).

Les valeurs que prend une nouvelle fiche, section [blank_cards] de la configuration (machincast.blank_cards) :
- un événement, « Artiste et titre » et « Fin de la liste » ;
- une séquence, « Artiste et titre » ;
- une banque, « Mode », « Artiste et titre », « Détection de silence », « Durée minimale des sonores » (2 secondes par
  défaut) et « Durée maximale des sonores » ;
- un sonore, « Toujours jouer sans les silences en début et en fin », « Crossfade de début » et « Crossfade de fin » : un nouveau stream,
  et chaque nouveau fichier qu'indexe Machin indexer.

Les textes sont ceux des fiches : ce module ne les importe pas, elles importent les préférences.
"""

import dataclasses

from PySide6.QtWidgets import (
	QCheckBox,
	QComboBox,
	QDoubleSpinBox,
	QFormLayout,
	QGroupBox,
	QHBoxLayout,
	QLabel,
	QVBoxLayout,
	QWidget,
)

from machincast.blank_cards import BlankCards
from machincast.i18n import _
from machincast.interface import scrolling
from machincast.interface.display import NUMBERS

EVENT_HIDINGS = (
	("inherited", _("According to the sequence, the bank or the sound")),
	("hidden", _("Hidden by the public name of the event")),
	("shown", _("Shown")),
)
SEQUENCE_HIDINGS = (
	("inherited", _("According to the bank or the sound")),
	("hidden", _("Hidden by the public name of the sequence")),
	("shown", _("Shown")),
)
BANK_HIDINGS = (
	("inherited", _("Inherited from the sound")),
	("hidden", _("Hidden by the bank's public name")),
	("shown", _("Shown")),
)
END_OF_LIST = (
	("replay", _("Replay the list")),
	("background_programming", _("Switch to the background programming")),
	("fallback", _("Switch to a fallback")),
	("lend_name", _("Lend its name to the background programming")),
)
BANK_MODES = (
	("sequential", _("Descending order of the sounds table")),
	("sequential_ascending", _("Ascending order of the sounds table")),
	("random", _("Random")),
	("filename_ascending", _("A→Z of the file name")),
	("filename_descending", _("Z→A of the file name")),
)
LONGEST = 3600.0
"""La plus longue durée réglable d'une banque, en secondes."""
NO_LIMIT = _("no limit")
"""Une durée de banque à 0 : sans durée minimale, ou sans durée maximale."""
SECONDS = " s"


def _choice(values: tuple[tuple[str, str], ...], current: str, name: str) -> QComboBox:
	combo = QComboBox()
	combo.setObjectName(name)
	for value, text in values:
		combo.addItem(text, value)
	combo.setCurrentIndex(max(combo.findData(current), 0))
	return combo


def _seconds(value: float, longest: float, name: str) -> QDoubleSpinBox:
	field = QDoubleSpinBox()
	field.setObjectName(name)
	field.setLocale(NUMBERS)
	field.setDecimals(1)
	field.setRange(0.0, longest)
	field.setSingleStep(0.5)
	field.setSuffix(SECONDS)
	field.setValue(value)
	return field


class BlankCardsPage(QWidget):
	def __init__(self, blank: BlankCards, longest_crossfade: float, parent: QWidget | None = None) -> None:
		"""longest_crossfade : le maximum des paramètres du service, en secondes ; une durée déjà réglée plus longue reste
		(https://github.com/dascritch/machincast/issues/1019)."""
		super().__init__(parent)
		self.longest_crossfade = longest_crossfade
		self.setObjectName("blank_cards")
		self.given = blank
		explanation = QLabel(
			_(
				"What a new card starts from. A card already saved, or a copy, keeps its own values; a new file that"
				" Machin indexer finds takes those of the sounds."
			)
		)
		explanation.setWordWrap(True)
		self.event_hiding = _choice(EVENT_HIDINGS, blank.event_hiding, "event_hiding")
		self.event_end_of_list = _choice(END_OF_LIST, blank.event_end_of_list, "event_end_of_list")
		self.sequence_hiding = _choice(SEQUENCE_HIDINGS, blank.sequence_hiding, "sequence_hiding")
		self.bank_mode = _choice(BANK_MODES, blank.bank_mode, "bank_mode")
		self.bank_hiding = _choice(BANK_HIDINGS, blank.bank_hiding, "bank_hiding")
		self.bank_silence_detection = QCheckBox(
			_("&Silence detection: the sounds are played without their detected silences")
		)
		self.bank_silence_detection.setObjectName("bank_silence_detection")
		self.bank_silence_detection.setChecked(blank.bank_silence_detection)
		self.bank_minimum_duration = _seconds(blank.bank_minimum_duration, LONGEST, "bank_minimum_duration")
		self.bank_maximum_duration = _seconds(blank.bank_maximum_duration, LONGEST, "bank_maximum_duration")
		for field in (self.bank_minimum_duration, self.bank_maximum_duration):
			field.setSpecialValueText(NO_LIMIT)
		self.sound_silence_detection = QCheckBox(_("Play without the detected silences"))
		self.sound_silence_detection.setObjectName("sound_silence_detection")
		self.sound_silence_detection.setChecked(blank.sound_silence_detection)
		self.has_start_crossfade, self.start_crossfade = self._crossfade(blank.sound_start_crossfade, "start_crossfade")
		self.has_end_crossfade, self.end_crossfade = self._crossfade(blank.sound_end_crossfade, "end_crossfade")
		event = QGroupBox(_("Event"))
		event_form = QFormLayout(event)
		event_form.addRow(_("&Artist and title"), self.event_hiding)
		event_form.addRow(_("End of the &list"), self.event_end_of_list)
		sequence = QGroupBox(_("Sequence"))
		QFormLayout(sequence).addRow(_("&Artist and title"), self.sequence_hiding)
		bank = QGroupBox(_("Bank"))
		bank_form = QFormLayout(bank)
		bank_form.addRow(_("&Mode"), self.bank_mode)
		bank_form.addRow(_("&Artist and title"), self.bank_hiding)
		bank_form.addRow(self.bank_silence_detection)
		bank_form.addRow(_("Minimum duration of the sounds"), self.bank_minimum_duration)
		bank_form.addRow(_("Maximum duration of the sounds"), self.bank_maximum_duration)
		sound = QGroupBox(_("Sound"))
		sound_form = QFormLayout(sound)
		sound_form.addRow(self.sound_silence_detection)
		sound_form.addRow(self.has_start_crossfade, self.start_crossfade)
		sound_form.addRow(self.has_end_crossfade, self.end_crossfade)
		arrangement = QVBoxLayout(self)
		arrangement.addWidget(explanation)
		columns = QHBoxLayout()
		left = QVBoxLayout()
		left.addWidget(event)
		left.addWidget(sequence)
		left.addWidget(sound)
		left.addStretch()
		columns.addLayout(left)
		columns.addWidget(bank)
		scrolling.separate(columns)
		arrangement.addLayout(columns)
		arrangement.addStretch()

	def _crossfade(self, seconds: float | None, name: str) -> tuple[QCheckBox, QDoubleSpinBox]:
		"""Une case et sa durée : décochée, pas de crossfade, la durée grisée."""
		text = _("Start crossfade")
		if name == "end_crossfade":
			text = _("End crossfade")
		box = QCheckBox(text)
		box.setObjectName(f"has_{name}")
		shown = (seconds) or (0.0)
		field = _seconds(shown, max(self.longest_crossfade, shown), name)
		box.setChecked(seconds is not None)
		field.setEnabled(seconds is not None)
		box.toggled.connect(field.setEnabled)
		return box, field

	def chosen(self) -> BlankCards:
		"""Les valeurs que montre l'onglet."""
		start = None
		if self.has_start_crossfade.isChecked():
			start = round(self.start_crossfade.value(), 1)
		end = None
		if self.has_end_crossfade.isChecked():
			end = round(self.end_crossfade.value(), 1)
		return dataclasses.replace(
			self.given,
			event_hiding=str(self.event_hiding.currentData()),
			event_end_of_list=str(self.event_end_of_list.currentData()),
			sequence_hiding=str(self.sequence_hiding.currentData()),
			bank_mode=str(self.bank_mode.currentData()),
			bank_hiding=str(self.bank_hiding.currentData()),
			bank_silence_detection=self.bank_silence_detection.isChecked(),
			bank_minimum_duration=round(self.bank_minimum_duration.value(), 1),
			bank_maximum_duration=round(self.bank_maximum_duration.value(), 1),
			sound_silence_detection=self.sound_silence_detection.isChecked(),
			sound_start_crossfade=start,
			sound_end_crossfade=end,
		)
