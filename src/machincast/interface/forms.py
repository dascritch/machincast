"""L'alignement des formulaires (QFormLayout), sous tout style (https://github.com/dascritch/machincast/issues/728).

Qt laisse un intitulé en haut de sa ligne, haut de 7/4 de sa taille au plus, et une case à cocher tout en haut : devant un
champ ou un bouton du style de KDE, plus hauts, ils ne sont plus à la hauteur de son texte. align leur donne la hauteur du
champ. Un champ de plusieurs lignes, comme une liste, garde son intitulé en haut.

KDE cale les intitulés à droite, contre leur champ. Des cases à cocher y feraient un escalier : un formulaire qui en a
pour intitulés s'aligne à gauche.
"""

from typing import cast

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QCheckBox, QFormLayout, QLayout, QLayoutItem, QWidget

from machincast.interface import sections

LINES = 3
"""Un champ plus haut que tant de lignes de texte en a plusieurs."""
LEFT = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter


def align(screen: QWidget) -> None:
	"""Aligne les formulaires d'un écran, une fois qu'il est construit."""
	sections.install(screen)
	for form in screen.findChildren(QFormLayout):
		for index in range(form.count()):
			item = cast(QLayoutItem, form.itemAt(index))
			_level(form, cast(QWidget, (item.widget()) or (item.layout())))


def _level(form: QFormLayout, field: QWidget | QLayout) -> None:
	"""L'intitulé de ce champ, s'il en a un, à sa hauteur ; un champ caché compte aussi, il se montrera."""
	label = form.labelForField(field)
	if label is None:
		return
	if isinstance(label, QCheckBox):
		form.setLabelAlignment(LEFT)
	height = max(field.sizeHint().height(), field.minimumSize().height())
	if height <= LINES * label.fontMetrics().height():
		label.setMinimumHeight(height)
