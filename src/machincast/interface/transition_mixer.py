"""La « mixette » de l'onglet « Enchaînements » : ce que l'antenne fera du volume des deux sonores
(https://github.com/dascritch/machincast/issues/1006, spec § 8.16).

Comme l'onglet Antenne met l'antenne entre le sonore en cours et le suivant, la mixette (Mixer) est entre le sonore sortant
et l'entrant (Side). Ses faders, son cross-fader et ses VU-mètres montrent, sans se régler : les volumes ne viennent que
des fondus. Un clic dessus le rappelle.
"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QGridLayout, QGroupBox, QLabel, QSlider, QVBoxLayout, QWidget

from machincast.i18n import _, decimal
from machincast.interface import dialogs
from machincast.interface.transition_rules import Mix, Transition
from machincast.interface.vu_meter import VuMeter

HEIGHT = 150
"""Points des faders et des VU-mètres en hauteur."""
METER_WIDTH = 56
FULL = 100
"""Un fader tout en haut, un cross-fader tout à droite."""
METERS = (_("Level of the outgoing sound"), _("Level of the mix"), _("Level of the incoming sound"))


def tenths(value: float) -> str:
	"""« 0,5 s »."""
	return decimal(f"{value:.1f} s")


def ending(rest: float) -> str:
	"""Ce qui reste du sortant."""
	if rest <= 0:
		return _("ended")
	return _("ends in {duration}").format(duration=tenths(rest))


def starting(played: float) -> str:
	"""Où en est l'entrant."""
	if played < 0:
		return _("starts in {duration}").format(duration=tenths(-played))
	return _("started {duration} ago").format(duration=tenths(played))


class Side(QGroupBox):
	"""Un des deux sonores : son titre, et où il en est."""

	def __init__(self, heading: str, parent: QWidget) -> None:
		super().__init__(heading, parent)
		self.name = QLabel(self)
		self.name.setWordWrap(True)
		self.time = QLabel(self)
		arrangement = QVBoxLayout(self)
		arrangement.addWidget(self.name)
		arrangement.addWidget(self.time)
		arrangement.addStretch(1)


class Mixer(QGroupBox):
	def __init__(self, parent: QWidget) -> None:
		super().__init__(_("Mixer"), parent)
		self.setToolTip(_("What the crossfades do to the volume of each sound; nothing is set here"))
		face = QWidget(self)
		# La souris ne prend aucun fader : les clics et la molette vont à la mixette.
		face.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
		self.outgoing = _fader(Qt.Orientation.Vertical, _("Volume of the outgoing sound"))
		self.incoming = _fader(Qt.Orientation.Vertical, _("Volume of the incoming sound"))
		self.cross = _fader(Qt.Orientation.Horizontal, _("Cross-fader, from the outgoing sound to the incoming one"))
		self.meters: list[VuMeter] = []
		"""Dans l'ordre de METERS."""
		parts = QGridLayout(face)
		parts.setContentsMargins(0, 0, 0, 0)
		for rank, name in enumerate(METERS):
			meter = VuMeter(face, vertical=True)
			meter.setFixedSize(METER_WIDTH, HEIGHT)
			meter.setAccessibleName(name)
			parts.addWidget(meter, 0, 2 * rank)
			self.meters.append(meter)
		parts.addWidget(self.outgoing, 0, 1)
		parts.addWidget(self.incoming, 0, 3)
		parts.addWidget(self.cross, 1, 0, 1, 5)
		arrangement = QVBoxLayout(self)
		arrangement.addWidget(face)
		arrangement.addStretch(1)

	def show_volumes(self, played: Transition, instant: float) -> None:
		for fader, volume in zip((self.outgoing, self.incoming, self.cross), played.faders(instant), strict=True):
			fader.setValue(round(volume * FULL))

	def show_levels(self, mix: Mix, position: float) -> None:
		"""Les niveaux de ce mélange, à cette position de la lecture."""
		for meter, reading in zip(self.meters, mix.readings(position), strict=True):
			meter.display(reading.levels, reading.peaks)

	def mouseReleaseEvent(self, _event: QMouseEvent) -> None:
		dialogs.inform(self, _("Mixer"), _("Hands off! I'm the one doing the mix!"))


def _fader(orientation: Qt.Orientation, name: str) -> QSlider:
	"""Il se montre, sans se prendre au clavier."""
	fader = QSlider(orientation)
	fader.setRange(0, FULL)
	fader.setAccessibleName(name)
	fader.setFocusPolicy(Qt.FocusPolicy.NoFocus)
	return fader
