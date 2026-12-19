"""Attendre le dessin de la forme d'onde, que la frise confie à un fil de travail
(https://github.com/dascritch/machincast/issues/949)."""

import time

from PySide6.QtCore import QCoreApplication
from PySide6.QtGui import QImage

from machincast.interface.timeline import Timeline

TIMEOUT = 20.0


def settle(timeline: Timeline) -> None:
	"""Repeint la frise, et attend que ce qu'elle montre soit à jour avec les mesures de sa forme d'onde."""
	deadline = time.monotonic() + TIMEOUT
	timeline.grab()
	while timeline.is_drawing():
		assert time.monotonic() < deadline, "la forme d'onde n'a pas été dessinée à temps"
		QCoreApplication.processEvents()
		time.sleep(0.002)
		timeline.grab()


def drawn_image(timeline: Timeline) -> QImage:
	"""La frise, une fois sa forme d'onde dessinée."""
	settle(timeline)
	return timeline.grab().toImage()
