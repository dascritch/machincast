"""L'alignement des formulaires (QFormLayout), sous tout style (https://github.com/dascritch/machincast/issues/728).

Qt laisse un intitulé en haut de sa ligne, haut de 7/4 de sa taille au plus, et une case à cocher tout en haut : devant un
champ ou un bouton du style de KDE, plus hauts, ils ne sont plus à la hauteur de son texte. align leur donne la hauteur du
champ. Un champ de plusieurs lignes, comme une liste, garde son intitulé en haut.

KDE cale les intitulés à droite, contre leur champ. Des cases à cocher y feraient un escalier : un formulaire qui en a
pour intitulés s'aligne à gauche.
"""

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import QCheckBox, QFormLayout, QLayoutItem, QWidget

LINES = 3
"""Un champ plus haut que tant de lignes de texte en a plusieurs."""
LEFT = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter


def align(screen: QWidget) -> None:
	"""Aligne les formulaires d'un écran, une fois qu'il est construit."""
	for form in screen.findChildren(QFormLayout):
		for row in range(form.rowCount()):
			_level(form, row)


def _level(form: QFormLayout, row: int) -> None:
	heading = form.itemAt(row, QFormLayout.ItemRole.LabelRole)
	field = form.itemAt(row, QFormLayout.ItemRole.FieldRole)
	if (heading is None) or (field is None):
		return
	label = heading.widget()
	if label is None:
		return
	if isinstance(label, QCheckBox):
		form.setLabelAlignment(LEFT)
	height = _wanted(field).height()
	if height <= LINES * label.fontMetrics().height():
		label.setMinimumHeight(height)


def _wanted(field: QLayoutItem) -> QSize:
	"""La taille du champ, même caché."""
	widget = field.widget()
	if widget is None:
		return field.sizeHint()
	return widget.sizeHint().expandedTo(widget.minimumSize())
