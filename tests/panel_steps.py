"""Étapes partagées des encarts dépliables des fiches (machincast.interface.expandable,
https://github.com/dascritch/machincast/issues/190) : ceux d'un sonore, et celui d'une banque.

Chargé comme greffon pytest par tests/conftest.py.
"""

from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QCheckBox, QFormLayout, QGroupBox, QLabel
from pytest_bdd import parsers, then, when
from pytestqt.qtbot import QtBot

from machincast.interface import expandable
from tests.interface_steps import NAME, Context, opened_card


def panels(interface: Context) -> list[QGroupBox]:
	"""Les encarts montrés par la fiche, dans l'ordre de leur création."""
	panels = []
	for group in opened_card(interface).findChildren(QGroupBox):
		if not group.isHidden():
			panels.append(group)
	return panels


def title(group: QGroupBox) -> str:
	"""Le titre de l'encart, sans la flèche ni le résumé d'un encart dépliable."""
	return str((group.property(expandable.TITLE)) or (group.title()))


def panel(interface: Context, name: str) -> QGroupBox:
	"""L'encart de ce titre, montré par la fiche."""
	(group,) = [candidate for candidate in panels(interface) if title(candidate) == name]
	return group


@when(parsers.parse("je clique sur le titre de l'encart « {name} »"))
def click_title(interface: Context, qtbot: QtBot, name: str) -> None:
	group = panel(interface, name)
	# Le titre est en haut de l'encart, à gauche.
	qtbot.mouseClick(group, Qt.MouseButton.LeftButton, pos=QPoint(12, 6))


@then(parsers.re(r"les encarts (?P<state>repliés|dépliés) de la fiche sont (?P<names>«.+)"))
def panels_according_to_state(interface: Context, state: str, names: str) -> None:
	found_list = []
	for group in panels(interface):
		if expandable.is_collapsed(group) is (state == "repliés"):
			found_list.append(title(group))
	assert found_list == NAME.findall(names)


def labels(group: QGroupBox) -> list[str]:
	"""Les libellés des lignes du formulaire de l'encart, dans l'ordre : l'étiquette, la case, ou la case seule, sans la
	marque de leur raccourci. Une ligne d'information masquée, sur toute la largeur, n'est pas un champ
	(applied_silences, https://github.com/dascritch/machincast/issues/672)."""
	form = group.findChild(QFormLayout)
	assert form is not None
	found_list: list[str] = []
	for line in range(form.rowCount()):

		def add_text(role, line) -> None:
			item = form.itemAt(line, role)
			if item is None:
				return
			widget = item.widget()
			information = (role == QFormLayout.ItemRole.SpanningRole) and (isinstance(widget, QLabel))
			if (information) and (widget.isHidden()):
				return
			if isinstance(widget, (QLabel, QCheckBox)):
				found_list.append(widget.text().replace("&", ""))

		for role in (QFormLayout.ItemRole.LabelRole, QFormLayout.ItemRole.SpanningRole):
			add_text(role, line)
	return found_list


@then(parsers.re(r"l'encart « (?P<name>[^»]+) » a les champs (?P<names>«.+)"))
def panel_fields(interface: Context, name: str, names: str) -> None:
	assert labels(panel(interface, name)) == NAME.findall(names)


@then(parsers.re(r"l'encart « (?P<name>[^»]+) » a pour titre « (?P<text>[^»]+) »$"))
def panel_title(interface: Context, name: str, text: str) -> None:
	assert panel(interface, name).title() == text
