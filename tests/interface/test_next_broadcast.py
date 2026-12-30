"""Scénarios de la prochaine diffusion des événements, et de sa reprogrammation
(https://github.com/dascritch/machincast/issues/670).

Les étapes de la fenêtre et des listes sont dans tests/interface_steps.py ; le choix du moment
(dialogs.choose_moment) est remplacé par ce que le scénario lui fait donner.
"""

from dataclasses import dataclass, field
from datetime import datetime

import pytest
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QMenu, QWidget
from pytest_bdd import given, parsers, scenarios, then, when

from machincast.interface import dialogs
from machincast.interface.calendar import Calendar
from machincast.interface.lists import NEXT_BROADCAST_POSITION
from tests.interface_steps import Context, lines, list_

scenarios("next_broadcast.feature")

RESCHEDULE = "Reprogrammer la prochaine diffusion…"


@dataclass
class Moments:
	chosen: list[datetime] = field(default_factory=list)
	shown: list[tuple[datetime, QWidget | None]] = field(default_factory=list)


@pytest.fixture
def moments(monkeypatch: pytest.MonkeyPatch) -> Moments:
	found = Moments()

	def moment(
		_parent: QWidget,
		_title: str,
		_text: str,
		proposed: datetime,
		_minimum: datetime,
		*,
		beside: QWidget | None = None,
	) -> datetime | None:
		found.shown.append((proposed, beside))
		return found.chosen.pop(0)

	monkeypatch.setattr(dialogs, "choose_moment", moment)
	return found


def _menu(interface: Context, name: str, column: int) -> QMenu | None:
	"""Le menu du clic droit sur la cellule de la ligne de l'événement, colonne comptée sans celle des anomalies."""
	opened = list_(interface)
	model = opened.model
	rows = []
	for row in range(model.rowCount()):
		if model.index(row, 1).data() == name:
			rows.append(row)
	(row,) = rows
	return opened.line_menu(opened.proxy.mapFromSource(model.index(row, column + 1)))


def _entry(interface: Context, name: str, column: int = NEXT_BROADCAST_POSITION) -> QAction | None:
	menu = _menu(interface, name, column)
	found = None
	if menu is not None:
		for action in menu.actions():
			if action.text() == RESCHEDULE:
				found = action
	return found


@given(parsers.parse("le choix du moment donnera « {moment} »"))
def will_choose(moments: Moments, moment: str) -> None:
	moments.chosen.append(datetime.fromisoformat(moment))


@when(
	parsers.parse(
		"je choisis « Reprogrammer la prochaine diffusion… » au clic droit sur la prochaine diffusion de « {name} »"
	)
)
def reschedule(interface: Context, moments: Moments, name: str) -> None:
	entry = _entry(interface, name)
	assert entry is not None
	entry.trigger()


@then("la prochaine diffusion des événements est :")
def next_broadcasts(interface: Context, datatable: list[list[str]]) -> None:
	shown = {}
	for line in lines(interface):
		shown[line["Nom"]] = line["Prochaine diffusion"]
	found = []
	for name, _value in datatable[1:]:
		found.append([name, shown.get(name, "absent")])
	assert found == datatable[1:], shown


@then(parsers.parse("le choix du moment a proposé « {moment} », à côté du calendrier de la semaine du {day:d} octobre"))
def proposed(moments: Moments, moment: str, day: int) -> None:
	((proposed_moment, beside),) = moments.shown
	assert isinstance(beside, Calendar), beside
	assert (proposed_moment, beside.days()[0].day, beside.days()[0].month) == (
		datetime.fromisoformat(moment),
		day,
		10,
	)


@then("le clic droit sur la prochaine diffusion propose :")
def offered(interface: Context, datatable: list[list[str]]) -> None:
	found = []
	for name, _state, _tooltip in datatable[1:]:
		entry = _entry(interface, name)
		assert entry is not None, name
		state = "inactive"
		if entry.isEnabled():
			state = "active"
		# Sans infobulle, Qt donne le texte de l'entrée.
		tooltip = entry.toolTip()
		if tooltip == entry.text():
			tooltip = ""
		found.append([name, state, tooltip])
	assert found == datatable[1:]


@then(parsers.parse("le clic droit sur le nom de « {name} » ne propose pas de reprogrammer"))
def not_on_name(interface: Context, name: str) -> None:
	assert _entry(interface, name, 0) is None
