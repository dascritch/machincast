"""La jauge d'une mémoire tampon (https://github.com/dascritch/machincast/issues/803).

Une barre qui se remplit avec le son reçu d'avance, « 1,2 s sur 2 s » : dans l'onglet Antenne, sous l'adresse du
stream d'un feed en cours (https://github.com/dascritch/machincast/issues/351), et dans la pré-écoute d'un stream.
Elle se cache tant qu'il n'y a rien à mesurer. Dans un fichier .ui, elle se place comme un widget promu,
BufferGauge, d'en-tête machincast/interface/buffer_gauge.h, que pyside6-uic importe de ce module.
"""

from PySide6.QtWidgets import QProgressBar, QWidget

from machincast.i18n import _, decimal

STEPS = 1000
"""La finesse de la barre : un millième de la mémoire tampon."""
SMALLEST_TARGET = 0.1
"""Une mémoire tampon plus courte compte pour 0,1 seconde : la barre ne divise jamais par zéro."""


def caption(level: float, target: float) -> str:
	"""« 1,2 s sur 2 s »."""
	return _("{level} s of {target} s").format(level=decimal(f"{level:.1f}"), target=decimal(f"{target:g}"))


class BufferGauge(QProgressBar):
	"""La jauge : show_level la remplit, ou la cache."""

	def __init__(self, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.setMaximum(STEPS)
		self.setValue(0)

	def show_level(self, level: float | None, target: float | None) -> bool:
		"""Le son reçu d'avance sur la mémoire tampon, en secondes ; caché si l'un des deux manque. Vrai si elle se
		montre."""
		shown = (level is not None) and (target is not None)
		self.setVisible(shown)
		if (level is None) or (target is None):
			return False
		self.setValue(round(min(level / max(target, SMALLEST_TARGET), 1.0) * STEPS))
		# Texte composé ici : les codes de format de Qt s'écrivent avec la notation %, que refuse socle.feature.
		self.setFormat(caption(level, target))
		return True
