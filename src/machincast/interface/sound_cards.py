"""Choix des cartes son de l'antenne et de la pré-écoute (https://github.com/dascritch/machincast/issues/339,
spec § 8.10 et § 8.11).

Le bloc SoundCards sert à la page « Audio » des préférences (machincast.interface.preferences) et à la fenêtre « Pour
bien démarrer » (machincast.interface.suggestions). Il choisit :

- le type de sortie (audio.output) : PipeWire, PulseAudio ou ALSA ; la sortie factice des essais n'est proposée que si
  elle est déjà configurée. Un autre type relit les cartes du poste : l'antenne reste à renseigner, sauf sur la sortie
  factice ; la pré-écoute garde sa carte si elle y est ;
- en mode service, le niveau et la sourdine de la carte de l'antenne, réglés aussitôt dans le PipeWire du service
  (machincast.service_mixer, https://github.com/dascritch/machincast/issues/381) ;
- la carte son de l'antenne (audio.device) et celle de la pré-écoute (audio.preview), chacune parmi les
  périphériques du poste (SoundCardsPort.outputs), la carte configurée en tête, et l'entrée « Sortie factice »
  (configuration.DUMMY). La carte choisie pour l'une est grisée dans l'autre, sortie factice comprise, sauf avec la
  sortie virtuelle d'un plugin (https://github.com/dascritch/machincast/issues/1103). Avec le
  service de diffusion, la carte de l'antenne se choisit parmi celles du PipeWire du service
  (SoundCardsPort.on_air_outputs, https://github.com/dascritch/machincast/issues/381) : celle qu'il occupe est
  cachée aux sessions du poste.

Les plugins y ajoutent les sorties de l'antenne qu'ils font, comme un stream vers un relais
(https://github.com/dascritch/machincast/issues/386) : le point ON_AIR_OUTPUTS, demandé à la construction du bloc, leur
fait répondre des OnAirOutput, une ligne chacune, en lecture seule, sous l'antenne et son niveau, cachées avec eux.

Le service de diffusion (machincast.service.ServiceState), lu par la fenêtre qui ouvre le bloc :

- installé, l'antenne ne prend pas la sortie factice : seule une installation provisoire, sans service, le peut ; sauf
  « Sortie virtuelle (streaming) » quand un plugin chargé fait quelque chose de l'antenne sans carte son (virtual_output
  de son manifest, https://github.com/dascritch/machincast/issues/822), sur une sortie PipeWire ou PulseAudio ;
- en marche, le type de sortie, la carte de l'antenne et son bouton « Tester » sont grisés, avec une infobulle qui dit
  d'arrêter la diffusion.

Les cartes et le son de test viennent d'un port (machincast.interface.sound_cards_port), sans GStreamer
(https://github.com/dascritch/machincast/issues/1015). « Tester » joue le son de test sur la carte de sa ligne,
2 secondes de sinusoïde à 1000 Hz, à -3 dB, relevé par un minuteur de Qt. Pendant le son, les deux boutons « Tester » sont grisés ; le bloc dit le son en cours, puis s'il a été joué. Un
bloc caché arrête son son de test, sauf s'il est réaffiché aussitôt (l'assistant masque puis réaffiche sa page à chaque changement).
"""

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass

from PySide6.QtCore import QTimer, Signal
from PySide6.QtGui import QHideEvent, QStandardItemModel
from PySide6.QtWidgets import QComboBox, QLabel, QPushButton, QWidget

from machincast import plugins, service, service_mixer
from machincast.configuration import DUMMY, VIRTUAL_OUTPUTS, AudioOutput
from machincast.devices import Device
from machincast.i18n import _
from machincast.interface.sound_cards_port import TEST_SOUND_DURATION, PlayedSound, SoundCardsPort
from machincast.interface.ui.sound_cards import Ui_SoundCards
from machincast.service import ABSENT, ServiceState
from machincast.unavailable import Unavailable

log = logging.getLogger(__name__)

ON_AIR_OUTPUTS = "interface.on_air_outputs"
"""Le point des sorties de l'antenne que font les plugins (https://github.com/dascritch/machincast/issues/386)."""


@dataclass(frozen=True)
class OnAirOutput:
	"""Une sortie de l'antenne qu'un plugin fait, montrée sous l'antenne : son intitulé, « Stream », et ce qu'elle
	est, « relais.example (MP3, 128 kb/s) »."""

	caption: str
	text: str
	tooltip: str = ""


TYPES: tuple[tuple[AudioOutput, str], ...] = (("pipewire", "PipeWire"), ("pulseaudio", "PulseAudio"), ("alsa", "ALSA"))
"""Les types de sortie proposés."""
DUMMY_TYPE: tuple[AudioOutput, str] = ("dummy", _("Dummy, no sound"))
"""La sortie factice des essais : proposée seulement si elle est déjà configurée."""
DUMMY_OUTPUT = _("Dummy output")
VIRTUAL_OUTPUT = _("Virtual output ({plugins})")
"""L'entrée de l'antenne sans carte son, quand des plugins la permettent (https://github.com/dascritch/machincast/issues/822)."""
TO_FILL_IN = _("(to fill in)")
"""L'antenne, tant qu'elle n'a pas de carte : Machin player refuse alors de diffuser."""
DUMMY_REFUSED = _(
	"Only without an installed broadcast service: the on-air output of a dedicated computer "
	"always plays on a sound card."
)
RUNNING_BROADCAST = _("Stop the broadcast to choose the on-air sound card.")
WITHOUT_CARD = _("Choose a sound card first.")
WITHOUT_SOUND = _("The dummy output plays no sound.")
TEST = _("Play 2 seconds of test sound on this card: a sine wave at 1000 Hz, at -3 dB")

MARGIN = 5.0
"""Secondes au-delà de la durée du son au bout desquelles un son de test qui ne finit pas est abandonné."""
LEVEL_UNAVAILABLE = _("On-air level unavailable: {error}")
LEVEL_DELAY = 150
"""Millisecondes d'attente avant de régler le niveau de l'antenne : le curseur qui glisse ne lance pas un wpctl par
pas."""
READING = 50
"""Millisecondes entre deux relèves du son de test."""


class SoundCards(QWidget):
	"""Le type de sortie, et les cartes son de l'antenne et de la pré-écoute, chacune avec son bouton « Tester »."""

	changed = Signal()
	"""Un autre choix : la fenêtre revoit si elle peut l'enregistrer (valide)."""

	def __init__(
		self,
		output: AudioOutput,
		on_air: str | None,
		preview: str | None,
		service: ServiceState = ABSENT,
		parent: QWidget | None = None,
		clock: Callable[[], float] = time.monotonic,
		*,
		port: SoundCardsPort,
	) -> None:
		super().__init__(parent)
		self.ui = Ui_SoundCards()
		self.ui.setupUi(self)
		self.service = service
		self.port = port
		self.clock = clock
		"""L'horloge monotone du poste : un son de test qui ne finit pas est abandonné."""
		self._sound: PlayedSound | None = None
		"""Le son de test en cours."""
		self._card = ""
		self._rows_on_air = True
		"""La ligne de l'antenne est montrée : son niveau aussi, en mode service."""
		self._end = 0.0
		self._reading = QTimer(self)
		self._reading.setInterval(READING)
		self._reading.timeout.connect(self.read_off)
		ui = self.ui
		types = list(TYPES)
		if output == "dummy":
			types.append(DUMMY_TYPE)
		for value, text in types:
			ui.output.addItem(text, value)
		ui.output.setCurrentIndex(ui.output.findData(output))
		self._fill_cards(on_air, preview)
		self.plugin_rows = self._plugin_rows()
		"""Les lignes des sorties de l'antenne que font les plugins."""
		ui.output.currentIndexChanged.connect(self._change_type)
		ui.on_air.currentIndexChanged.connect(self._refresh)
		ui.preview.currentIndexChanged.connect(self._refresh)
		ui.test_on_air.clicked.connect(lambda: self._test(ui.on_air))
		ui.test_preview.clicked.connect(lambda: self._test(ui.preview))
		# Le niveau et la sourdine de la carte de l'antenne, dans le PipeWire du service
		# (https://github.com/dascritch/machincast/issues/381).
		self._level_timer = QTimer(self)
		self._level_timer.setSingleShot(True)
		self._level_timer.setInterval(LEVEL_DELAY)
		self._level_timer.timeout.connect(self._apply_level)
		ui.on_air_level.valueChanged.connect(self._level_moved)
		ui.on_air_mute.toggled.connect(self._mute)
		ui.on_air.currentIndexChanged.connect(self._read_level)
		ui.output.currentIndexChanged.connect(self._read_level)
		self._say("")
		self._refresh()
		self._read_level()

	# ─── Ce qui est choisi ─────────────────────────────────────

	def chosen_output(self) -> AudioOutput:
		output: AudioOutput = self.ui.output.currentData()
		return output

	def chosen_on_air(self) -> str | None:
		data = self.ui.on_air.currentData()
		if data is None:
			return None
		return str(data)

	def chosen_preview(self) -> str | None:
		data = self.ui.preview.currentData()
		if data is None:
			return None
		return str(data)

	def valid(self) -> bool:
		"""Une pré-écoute, sur une autre carte que l'antenne."""
		preview = self.chosen_preview()
		return (preview is not None) and (self._taken(preview) != self.chosen_on_air())

	# ─── Listes ────────────────────────────────────────────────

	def _fill_cards(self, on_air: str | None, preview: str | None) -> None:
		found_list = self.port.outputs(self.chosen_output())
		for choice in (self.ui.on_air, self.ui.preview):
			choice.blockSignals(True)
			choice.clear()
		_fill(self.ui.on_air, on_air, self.port.on_air_outputs(self.chosen_output()), self._on_air_label())
		_fill(self.ui.preview, preview, found_list)
		for choice in (self.ui.on_air, self.ui.preview):
			choice.blockSignals(False)

	def _on_air_label(self) -> str:
		"""« Sortie factice » pour l'antenne, ou « Sortie virtuelle (streaming) » si des plugins la permettent."""
		names = plugins.active().virtual_outputs
		return {False: DUMMY_OUTPUT, True: VIRTUAL_OUTPUT.format(plugins=", ".join(names))}[names != []]

	def _virtual(self) -> bool:
		"""Des plugins permettent l'antenne sans carte son, sur une sortie qui sait la jouer."""
		return all([plugins.active().virtual_outputs != [], self.chosen_output() in VIRTUAL_OUTPUTS])

	def _taken(self, card: str | None) -> str | None:
		"""La carte que l'autre choix ne peut pas prendre ; aucune, "", pour l'antenne en sortie virtuelle et la pré-écoute
		désactivée, qui vont ensemble : un poste à une seule carte (https://github.com/dascritch/machincast/issues/1103)."""
		if (card == DUMMY) and (self._virtual()):
			return ""
		return card

	def _change_type(self) -> None:
		"""Les cartes du nouveau type : l'antenne reste à renseigner, sauf sur la sortie factice ; la pré-écoute garde
		la sienne si elle y est, sinon la première autre carte, sinon la sortie factice."""
		on_air = None
		if self.chosen_on_air() == DUMMY:
			on_air = DUMMY
		found_list = []
		for p in self.port.outputs(self.chosen_output()):
			found_list.append(p.identifier)
		preview = self.chosen_preview()
		if (preview != DUMMY) and (preview not in found_list):
			preview = DUMMY
			for card in found_list:
				if card != on_air:
					preview = card
					break
		self._fill_cards(on_air, preview)
		self._refresh()

	def _refresh(self) -> None:
		"""Grise ce qui ne peut pas être choisi, et les boutons qui ne peuvent pas servir."""
		ui = self.ui
		on_air, preview = self.chosen_on_air(), self.chosen_preview()
		_grey_out(ui.on_air, self._taken(preview), refuse_dummy=all([self.service.installed, not self._virtual()]))
		_grey_out(ui.preview, self._taken(on_air), refuse_dummy=False)
		locked = (self.service.installed) and (self.service.running)
		for item in (ui.output, ui.on_air):
			item.setEnabled(not locked)
		ui.output.setToolTip(_("The audio server through which the on-air output and the pre-listen go"))
		ui.on_air.setToolTip(_("The sound card on which Machin player broadcasts on air"))
		if locked:
			for item in (ui.output, ui.on_air):
				item.setToolTip(RUNNING_BROADCAST)
		ongoing = self._sound is not None
		_set_button(ui.test_on_air, on_air, ongoing=ongoing, locked=locked)
		_set_button(ui.test_preview, preview, ongoing=ongoing, locked=False)
		self.changed.emit()

	def keep_rows(self, *, on_air: bool, preview: bool) -> None:
		"""Les lignes que montre la fenêtre qui l'accueille (https://github.com/dascritch/machincast/issues/389) : le
		type de sortie, l'antenne et son niveau pour les paramètres du service ; la pré-écoute pour les préférences de
		l'interface. Une ligne cachée garde son choix, que rendent chosen_output, chosen_on_air et chosen_preview."""
		self._rows_on_air = on_air
		ui = self.ui
		form = ui.form
		form.setRowVisible(ui.output, on_air)
		form.setRowVisible(ui.on_air_line, on_air)
		for text in self.plugin_rows:
			form.setRowVisible(text, on_air)
		form.setRowVisible(ui.preview_line, preview)
		self._read_level()

	def _plugin_rows(self) -> list[QLabel]:
		"""Les lignes des plugins, sous l'antenne et son niveau ; une réponse d'un autre type est consignée, et laissée."""
		found = []
		form = self.ui.form
		row, _role = form.getLayoutPosition(self.ui.on_air_level_line)
		for plugin, answer in plugins.active().points.collect(ON_AIR_OUTPUTS, {"parent": self}):
			answer_list = answer
			if not isinstance(answer_list, list):
				answer_list = [answer_list]
			for output in answer_list:
				if not isinstance(output, OnAirOutput):
					log.warning(
						_("plugin “{plugin}”: an output of the on-air sound card is expected").format(plugin=plugin)
					)
				else:
					row += 1
					text = QLabel(output.text, self)
					text.setObjectName("on_air_output")
					text.setToolTip(output.tooltip)
					text.setWordWrap(True)
					form.insertRow(row, output.caption, text)
					found.append(text)
		return found

	# ─── Niveau de l'antenne, en mode service ──────────────────

	def _service_card(self) -> str | None:
		"""La carte de l'antenne réglable dans le PipeWire du service : en mode service, sur la sortie PipeWire, une
		vraie carte ; None sinon."""
		card = self.chosen_on_air()
		if (not self._rows_on_air) or (not self.service.installed) or (self.chosen_output() != "pipewire"):
			return None
		if card in (None, DUMMY):
			return None
		if service.pipewire_socket() is None:
			return None
		return card

	def _show_level(self, *, visible: bool) -> None:
		self.ui.form.setRowVisible(self.ui.on_air_level_line, visible)

	def _read_level(self) -> None:
		"""Le niveau et la sourdine de la carte, tels que le PipeWire du service les a ; indisponibles, la raison est
		dans l'infobulle."""
		ui = self.ui
		card = self._service_card()
		self._show_level(visible=card is not None)
		if card is None:
			return
		try:
			found = service_mixer.level(card)
		except service_mixer.Unavailable as error:
			for item in (ui.on_air_level, ui.on_air_mute):
				item.setEnabled(False)
				item.setToolTip(LEVEL_UNAVAILABLE.format(error=error))
			ui.on_air_level_value.setText("")
			return
		for item in (ui.on_air_level, ui.on_air_mute):
			item.setEnabled(True)
			item.blockSignals(True)
		ui.on_air_level.setValue(round(found.volume * 100))
		ui.on_air_mute.setChecked(found.muted)
		for item in (ui.on_air_level, ui.on_air_mute):
			item.blockSignals(False)
		self._show_value()

	def _show_value(self) -> None:
		self.ui.on_air_level_value.setText(_("{level} %").format(level=self.ui.on_air_level.value()))

	def _level_moved(self) -> None:
		self._show_value()
		self._level_timer.start()

	def _apply_level(self) -> None:
		card = self._service_card()
		if card is None:
			return
		try:
			service_mixer.set_volume(card, self.ui.on_air_level.value() / 100)
		except service_mixer.Unavailable as error:
			self._say(LEVEL_UNAVAILABLE.format(error=error))

	def _mute(self, muted: bool) -> None:  # noqa: FBT001  # signal de Qt : le booléen arrive par sa position
		card = self._service_card()
		if card is None:
			return
		try:
			service_mixer.set_muted(card, muted=muted)
		except service_mixer.Unavailable as error:
			self._say(LEVEL_UNAVAILABLE.format(error=error))

	# ─── Son de test ───────────────────────────────────────────

	def _test(self, choice: QComboBox) -> None:
		card = choice.currentData()
		if (self._sound is not None) or (card is None) or (card == DUMMY):
			return
		self._card = choice.currentText()
		try:
			self._sound = self.port.play_test(self.chosen_output(), str(card), on_air=choice is self.ui.on_air)
		except Unavailable as error:
			self._say(self._impossible(str(error)))
			return
		self._end = self.clock() + TEST_SOUND_DURATION + MARGIN
		self._say(_("Test sound on “{card}”…").format(card=self._card))
		self._reading.start()
		self._refresh()

	def _impossible(self, reason: str) -> str:
		return _("Test sound impossible on “{card}”: {reason}").format(card=self._card, reason=reason)

	def read_off(self) -> None:
		"""Où en est le son de test en cours ; appelé par le minuteur."""
		if self._sound is None:
			return
		try:
			played = self._sound.read()
		except Unavailable as error:
			self._finish(self._impossible(str(error)))
			return
		if played:
			self._finish(_("Test sound played on “{card}”.").format(card=self._card))
			return
		if self.clock() > self._end:
			self._finish(self._impossible(_("the card does not answer.")))

	def _finish(self, text: str) -> None:
		self.halt()
		self._say(text)

	def halt(self) -> None:
		"""Arrête le son de test en cours, sans l'attendre."""
		self._reading.stop()
		if self._sound is not None:
			self._sound.close()
		self._sound = None
		self._refresh()

	def hideEvent(self, event: QHideEvent) -> None:
		"""Un assistant masque puis réaffiche sa page à chaque changement : le son ne s'arrête que si le bloc est encore
		caché après ce tour de la boucle d'événements (https://github.com/dascritch/machincast/issues/372)."""
		QTimer.singleShot(0, self, self._halt_if_hidden)
		super().hideEvent(event)

	def _halt_if_hidden(self) -> None:
		if not self.isVisible():
			self.halt()

	def _say(self, text: str) -> None:
		self.ui.trial.setText(text)
		self.ui.trial.setVisible(text != "")

	def text(self) -> str:
		"""Ce que le bloc dit du son de test."""
		return str(self.ui.trial.text())


def _fill(
	choice: QComboBox,
	current: str | None,
	found_list: list[Device],
	dummy_label: str = DUMMY_OUTPUT,
) -> None:
	"""La carte configurée d'abord, « (introuvable) » si elle n'est pas sur le poste, « (à renseigner) » s'il n'y en a
	pas ; puis les autres cartes du poste ; puis la sortie factice, si elle n'est pas déjà en tête."""
	if current is None:
		choice.addItem(TO_FILL_IN, None)
	else:
		if current == DUMMY:
			choice.addItem(dummy_label, DUMMY)
		else:
			name = _("{device} (not found)").format(device=current)
			for p in found_list:
				if p.identifier == current:
					name = p.name
					break
			choice.addItem(name, current)
	for device in found_list:
		if device.identifier != current:
			choice.addItem(device.name, device.identifier)
	if current != DUMMY:
		choice.addItem(dummy_label, DUMMY)
	choice.setCurrentIndex(0)


def _grey_out(choice: QComboBox, excluded: object, *, refuse_dummy: bool) -> None:
	"""La carte de l'autre choix est grisée ; la sortie factice aussi, si elle est refusée."""
	model = choice.model()
	assert isinstance(model, QStandardItemModel)
	for index in range(choice.count()):
		data = choice.itemData(index)
		line = model.item(index)
		refused = (data == DUMMY) and (refuse_dummy)
		line.setEnabled((data != excluded) and (not refused))
		tooltip = ""
		if refused:
			tooltip = DUMMY_REFUSED
		line.setToolTip(tooltip)


def _set_button(button: QPushButton, card: str | None, *, ongoing: bool, locked: bool) -> None:
	tooltip = TEST
	if locked:
		tooltip = RUNNING_BROADCAST
	else:
		if card is None:
			tooltip = WITHOUT_CARD
		else:
			if card == DUMMY:
				tooltip = WITHOUT_SOUND
	button.setToolTip(tooltip)
	button.setEnabled((tooltip == TEST) and (not ongoing))
