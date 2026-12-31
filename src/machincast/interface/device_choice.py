"""La liste déroulante des périphériques audio (https://github.com/dascritch/machincast/issues/1033).

Le poste donne leurs noms aux périphériques, et celui d'un contrôleur de carte mère passe 90 caractères : une QComboBox
s'élargit pour son nom le plus long, et la page avec elle. Celle-ci prend la place qu'on lui laisse. Un nom trop long y
est abrégé en son milieu, car les sorties d'une même carte ne se distinguent que par leur fin ; il se lit en entier dans
l'infobulle et dans la liste dépliée. Elle sert aussi à d'autres longs noms, comme celui d'une banque dont l'onglet
« Enchaînements » essaie les réglages (https://github.com/dascritch/machincast/issues/1291).
"""

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QHelpEvent
from PySide6.QtWidgets import QComboBox, QSizePolicy, QStyle, QStyleOptionComboBox, QToolTip, QWidget

SHORTEST = 20
"""Les caractères d'un nom que la liste montre au moins."""


class DeviceChoice(QComboBox):
	def __init__(self, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
		self.setMinimumContentsLength(SHORTEST)
		# Le style de KDE n'élargit que les champs d'un formulaire qui le demandent.
		self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

	def initStyleOption(self, option: QStyleOptionComboBox) -> None:
		super().initStyleOption(option)
		field = self.style().subControlRect(
			QStyle.ComplexControl.CC_ComboBox, option, QStyle.SubControl.SC_ComboBoxEditField, self
		)
		# Le style écrit le nom à un pixel de chaque bord du champ.
		room = field.width() - 2
		option.currentText = self.fontMetrics().elidedText(self.currentText(), Qt.TextElideMode.ElideMiddle, room)

	def showPopup(self) -> None:
		view = self.view()
		view.setMinimumWidth(view.sizeHintForColumn(0) + 2 * view.frameWidth())
		super().showPopup()

	def event(self, event: QEvent) -> bool:
		if isinstance(event, QHelpEvent):
			QToolTip.showText(event.globalPos(), f"{self.currentText()}\n{self.toolTip()}".strip(), self)
			return True
		return super().event(event)
