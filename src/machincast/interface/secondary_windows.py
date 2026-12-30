"""Les fenêtres secondaires de l'interface (https://github.com/dascritch/machincast/issues/854).

Une fenêtre non modale, ouverte depuis la fenêtre principale, prend sa taille moins une marge, pour que ses éléments
soient lisibles sans la redimensionner ; Ctrl+W ferme n'importe quelle fenêtre autre que la principale, dont Ctrl+W
ferme l'onglet ouvert (machincast.interface.tab_manager).
"""

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtGui import QKeyEvent, QKeySequence
from PySide6.QtWidgets import QApplication, QWidget

WIDTH_MARGIN = 60
"""Les points de largeur de moins qu'une fenêtre non modale a, par rapport à la fenêtre principale."""
HEIGHT_MARGIN = 40
"""Les points de hauteur de moins."""
CLOSE = "Ctrl+W"


def fit(secondary: QWidget, main: QWidget | None) -> None:
	"""La taille de la fenêtre principale, moins 60 points de large et 40 de haut, sans passer sous le minimum de la
	fenêtre ; sans fenêtre principale, la fenêtre garde sa taille."""
	if main is None:
		return
	width = max(main.width() - WIDTH_MARGIN, secondary.minimumWidth())
	height = max(main.height() - HEIGHT_MARGIN, secondary.minimumHeight())
	secondary.resize(width, height)


class CloseKey(QObject):
	"""Ctrl+W ferme la fenêtre qui reçoit la touche, sauf la fenêtre principale, qui a le sien pour l'onglet ouvert.
	Le filtre est celui de l'application : une fenêtre secondaire, un champ de texte ou un tableau compris, n'a pas à
	connaître ce raccourci."""

	def __init__(self, main: QWidget) -> None:
		super().__init__(main)
		self.main = main
		application = QApplication.instance()
		if application is not None:
			application.installEventFilter(self)

	def release(self) -> None:
		"""La fenêtre principale se ferme : le filtre s'en va avec elle."""
		application = QApplication.instance()
		if application is not None:
			application.removeEventFilter(self)

	def eventFilter(self, object_: QObject, event: QEvent) -> bool:
		if (event.type() != QEvent.Type.KeyPress) or (not isinstance(event, QKeyEvent)):
			return False
		if QKeySequence(event.keyCombination()).toString() != CLOSE:
			return False
		if not isinstance(object_, QWidget):
			return False
		target = object_.window()
		if (target is self.main) or (target.windowType() == Qt.WindowType.Widget):
			return False
		target.close()
		return True
