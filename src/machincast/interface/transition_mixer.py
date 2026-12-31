"""La « mixette » de l'onglet « Enchaînements » : ce que l'antenne fera du volume des deux sonores
(https://github.com/dascritch/machincast/issues/1006, spec § 8.16).

Comme l'onglet Antenne met l'antenne entre le sonore en cours et le suivant, la mixette (Mixer) est entre le sonore sortant
et l'entrant (Side). Ses faders, son cross-fader et ses VU-mètres montrent, sans se régler : les volumes ne viennent que
des fondus. Un clic dessus le rappelle.
"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QGridLayout, QGroupBox, QHBoxLayout, QLabel, QSlider, QVBoxLayout, QWidget

from machincast.i18n import _, decimal
from machincast.interface import dialogs
from machincast.interface.vu_meter import VuMeter
from machincast.listening.level_reading import Reading

HEIGHT = 150
"""Points des faders et des VU-mètres en hauteur."""
METER_WIDTH = 56
FULL = 100
"""Un fader tout en haut, un cross-fader tout à droite."""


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


def _line(first: QWidget, last: QWidget, stretched: QWidget) -> QHBoxLayout:
	line = QHBoxLayout()
	line.addWidget(first)
	line.addWidget(last)
	line.setStretchFactor(stretched, 1)
	return line


class Side(QGroupBox):
	"""Un des deux sonores : son titre et sa fiche, ce qui le choisit, où il en est, et ses réglages."""

	def __init__(
		self,
		heading: str,
		title: tuple[QWidget, QWidget],
		choices: tuple[QWidget, QWidget],
		fields: QWidget,
		parent: QWidget,
	) -> None:
		super().__init__(heading, parent)
		self.time = QLabel(self)
		arrangement = QVBoxLayout(self)
		arrangement.addLayout(_line(*title, stretched=title[0]))
		arrangement.addLayout(_line(*choices, stretched=choices[1]))
		arrangement.addWidget(self.time)
		arrangement.addWidget(fields)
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
		self.meters = (
			_meter(_("Level of the outgoing sound")),
			_meter(_("Level of the mix")),
			_meter(_("Level of the incoming sound")),
		)
		parts = QGridLayout(face)
		parts.setContentsMargins(0, 0, 0, 0)
		parts.addWidget(self.meters[0], 0, 0)
		parts.addWidget(self.outgoing, 0, 1)
		parts.addWidget(self.meters[1], 0, 2)
		parts.addWidget(self.incoming, 0, 3)
		parts.addWidget(self.meters[2], 0, 4)
		parts.addWidget(self.cross, 1, 0, 1, 5)
		arrangement = QVBoxLayout(self)
		arrangement.addWidget(face)
		arrangement.addStretch(1)

	def show_mix(self, faders: tuple[float, float, float], readings: tuple[Reading, Reading, Reading]) -> None:
		"""Les volumes (Transition.faders) et les niveaux (Mix.readings) à un instant."""
		self.outgoing.setValue(round(faders[0] * FULL))
		self.incoming.setValue(round(faders[1] * FULL))
		self.cross.setValue(round(faders[2] * FULL))
		for meter, reading in zip(self.meters, readings, strict=True):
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


def _meter(name: str) -> VuMeter:
	meter = VuMeter(vertical=True)
	meter.setFixedSize(METER_WIDTH, HEIGHT)
	meter.setAccessibleName(name)
	return meter
