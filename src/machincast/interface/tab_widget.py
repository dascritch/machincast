"""Des onglets qui ne montrent le focus de leur barre qu'à qui navigue au clavier
(https://github.com/dascritch/machincast/issues/728).

La barre d'onglets reçoit le focus dès l'ouverture d'une fenêtre, et le style de KDE souligne alors le titre de l'onglet
ouvert, déjà marqué d'un trait. Le souligné ne vient ici que d'un focus donné par Tab, Maj+Tab ou un raccourci : il dit où
l'on est à qui n'a pas la souris (RGAA, critère 10.7).
"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QFocusEvent
from PySide6.QtWidgets import QStyle, QStyleOptionTab, QTabBar, QTabWidget, QWidget

KEYBOARD = (Qt.FocusReason.TabFocusReason, Qt.FocusReason.BacktabFocusReason, Qt.FocusReason.ShortcutFocusReason)
RETURNS = (Qt.FocusReason.ActiveWindowFocusReason, Qt.FocusReason.PopupFocusReason)
"""Le focus revient d'une autre fenêtre ou d'un menu : il garde l'origine qu'il avait."""


class TabBar(QTabBar):
	def __init__(self, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self._by_keyboard = False

	def focusInEvent(self, event: QFocusEvent) -> None:
		if event.reason() not in RETURNS:
			self._by_keyboard = event.reason() in KEYBOARD
		super().focusInEvent(event)

	def initStyleOption(self, option: QStyleOptionTab, tabIndex: int) -> None:
		super().initStyleOption(option, tabIndex)
		if not self._by_keyboard:
			option.state &= ~QStyle.StateFlag.State_HasFocus


class TabWidget(QTabWidget):
	def __init__(self, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.setTabBar(TabBar(self))
