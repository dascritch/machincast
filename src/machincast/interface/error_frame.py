"""Une erreur bloquante, en haut d'un écran : un texte dans un cadre au liseré rouge
(https://github.com/dascritch/machincast/issues/270). Celle d'une fiche refusée (machincast.interface.card), et celle de
la base de données inaccessible (machincast.interface.lost_database)."""

from PySide6.QtWidgets import QLabel, QWidget

from machincast.i18n import _

RED = "#d32f2f"
"""Lisible sur un fond clair comme sur un fond sombre."""
NAME = "blocking_error"
OUTLINE = f"QLabel#{NAME} {{ border: 4px solid {RED}; padding: 6px; }}"


def error_frame(parent: QWidget) -> QLabel:
	"""Le cadre, caché tant qu'il n'a pas d'erreur à dire."""
	frame = QLabel(parent)
	frame.setObjectName(NAME)
	frame.setWordWrap(True)
	frame.setStyleSheet(OUTLINE)
	frame.setAccessibleName(_("Error"))
	frame.hide()
	return frame
