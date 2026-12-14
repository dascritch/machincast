"""Scénarios des fenêtres secondaires de l'interface (https://github.com/dascritch/machincast/issues/854).

Les étapes de la fenêtre et des menus sont dans tests/interface_steps.py et tests/menu_steps.py.
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget
from pytest_bdd import parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from tests.interface_steps import Context, window

scenarios("secondary_windows.feature")


def secondary_windows(interface: Context) -> list[QWidget]:
	"""Les fenêtres ouvertes, non modales, de la fenêtre de l'interface, hors elle-même."""
	found = []
	for widget in window(interface).findChildren(QWidget):
		if (widget.isWindow()) and (widget.isVisible()):
			found.append(widget)
	return found


def the_secondary_window(interface: Context) -> QWidget:
	opened = secondary_windows(interface)
	assert len(opened) == 1, opened
	return opened[0]


@then("une fenêtre secondaire est ouverte")
def one_opened(interface: Context) -> None:
	the_secondary_window(interface)


@when("j'appuie sur « Ctrl+W » dans la fenêtre secondaire")
def close_key(interface: Context, qtbot: QtBot) -> None:
	opened = the_secondary_window(interface)
	with qtbot.waitActive(opened):
		opened.activateWindow()
	focus = opened.focusWidget()
	target = opened
	if focus is not None:
		target = focus
	qtbot.keyClick(target, "w", modifier=Qt.KeyboardModifier.ControlModifier)


@then("aucune fenêtre secondaire n'est ouverte")
def none_opened(interface: Context) -> None:
	assert secondary_windows(interface) == []


@when(parsers.parse("la fenêtre de l'interface mesure {width:d} points de large sur {height:d} de haut"))
def resize_main(interface: Context, qtbot: QtBot, width: int, height: int) -> None:
	window(interface).resize(width, height)
	qtbot.waitUntil(lambda: window(interface).width() == width, timeout=2000)


@then(parsers.parse("la fenêtre secondaire mesure {width:d} points de large sur {height:d} de haut"))
def secondary_size(interface: Context, width: int, height: int) -> None:
	opened = the_secondary_window(interface)
	assert (opened.width(), opened.height()) == (width, height)
