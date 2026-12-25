"""Scénarios des listes de cartes son et d'entrées audio (https://github.com/dascritch/machincast/issues/1033)."""

from PySide6.QtCore import QEvent, QPoint
from PySide6.QtGui import QHelpEvent
from PySide6.QtWidgets import QApplication, QStyle, QStyleOptionComboBox, QToolTip
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.interface.device_choice import DeviceChoice

scenarios("device_choice.feature")


@given(
	parsers.parse("une liste de périphériques de {width:d} pixels, d'infobulle « {tooltip} », avec :"),
	target_fixture="choice",
)
def choice_(qtbot: QtBot, width: int, tooltip: str, datatable: list[list[str]]) -> DeviceChoice:
	choice = DeviceChoice()
	qtbot.addWidget(choice)
	choice.setToolTip(tooltip)
	for row in datatable[1:]:
		choice.addItem(row[0].strip())
	choice.setFixedWidth(width)
	choice.show()
	qtbot.waitExposed(choice)
	return choice


@when(parsers.parse("j'y choisis le nom {number:d}"))
def choose(choice: DeviceChoice, number: int) -> None:
	choice.setCurrentIndex(number - 1)


@when("je survole la liste")
def hover(choice: DeviceChoice) -> None:
	place = QPoint(5, 5)
	QApplication.sendEvent(choice, QHelpEvent(QEvent.Type.ToolTip, place, choice.mapToGlobal(place)))


@when("je déplie la liste")
def unfold(choice: DeviceChoice, qtbot: QtBot) -> None:
	choice.showPopup()
	qtbot.waitUntil(choice.view().isVisible)


def _shown(choice: DeviceChoice) -> tuple[str, int]:
	"""Le nom que la liste dessine, et la largeur qu'elle a pour lui."""
	option = QStyleOptionComboBox()
	choice.initStyleOption(option)
	field = choice.style().subControlRect(
		QStyle.ComplexControl.CC_ComboBox, option, QStyle.SubControl.SC_ComboBoxEditField, choice
	)
	return option.currentText, field.width()


@then(parsers.parse("elle montre un nom abrégé, de « {start} » à « {end} », qui tient dans sa place"))
def shortened(choice: DeviceChoice, start: str, end: str) -> None:
	text, width = _shown(choice)
	assert (text.startswith(start)) and ("…" in text) and (text.endswith(end)), text
	assert choice.fontMetrics().horizontalAdvance(text) <= width


@then(parsers.parse("elle montre « {name} »"))
def whole(choice: DeviceChoice, name: str) -> None:
	assert _shown(choice)[0] == name


@then(parsers.parse("l'infobulle montrée est « {name} », puis « {tooltip} »"))
def shown_tooltip(name: str, tooltip: str) -> None:
	assert QToolTip.text() == f"{name}\n{tooltip}"


@then("chaque nom y a la place de son texte")
def unfolded_whole(choice: DeviceChoice) -> None:
	view = choice.view()
	needed = max(choice.fontMetrics().horizontalAdvance(choice.itemText(index)) for index in range(choice.count()))
	assert view.viewport().width() >= max(needed, view.sizeHintForColumn(0))


@then(parsers.parse("la liste demande la même largeur qu'avec le seul nom « {name} »"))
def same_width(choice: DeviceChoice, qtbot: QtBot, name: str) -> None:
	other = DeviceChoice()
	qtbot.addWidget(other)
	other.addItem(name)
	assert choice.sizeHint().width() == other.sizeHint().width()
