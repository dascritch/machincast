"""Scénarios de l'écran de l'historique sur la doublure de son port (https://github.com/dascritch/machincast/issues/1159)."""

from datetime import datetime, timedelta
from pathlib import Path

import pytest
from PySide6.QtWidgets import QWidget
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.clock import FixedClock
from machincast.interface import dialogs
from machincast.interface.airplay_tab import AirplayScreen
from machincast.interface.lists import WORDS
from machincast.interface.plays_repository import DisplayedPlay
from tests.airplay_steps import a
from tests.doubles.plays import InMemoryPlays
from tests.doubles.search import InMemorySearch
from tests.interface_steps import NAME

scenarios("airplay_screen.feature")

MINUTE = timedelta(minutes=1)


@pytest.fixture
def repository() -> InMemoryPlays:
	return InMemoryPlays()


@pytest.fixture
def announced() -> list[str]:
	return []


def _play(title: str, start: datetime) -> DisplayedPlay:
	return DisplayedPlay(start, start + MINUTE, MINUTE, None, title, None, None, None, without_incident=True)


@given(
	parsers.parse(
		"les passages de « {first} » à {first_hour} et de « {second} » à {second_hour}, l'écran de l'historique à {now}"
	),
	target_fixture="screen",
)
def screen(
	repository: InMemoryPlays,
	announced: list[str],
	qtbot: QtBot,
	first: str,
	first_hour: str,
	second: str,
	second_hour: str,
	now: str,
) -> AirplayScreen:
	repository.displayed = [_play(first, a(first_hour)), _play(second, a(second_hour))]
	opened = AirplayScreen(repository, InMemorySearch(WORDS), FixedClock(a(now)))
	opened.announces.connect(announced.append)
	qtbot.addWidget(opened)
	return opened


@when("l'écran de l'historique s'affiche")
def shown(screen: AirplayScreen) -> None:
	screen.show()
	screen.refresh()


@when(parsers.parse("je règle l'écran de l'historique sur {hours:d} heure"))
def set_hours(screen: AirplayScreen, hours: int) -> None:
	screen.hours.setValue(hours)


@when("la base ne répond plus à l'écran de l'historique")
def unreachable(repository: InMemoryPlays) -> None:
	repository.error = "connexion perdue"


@when("l'écran de l'historique se relit")
def refreshed(screen: AirplayScreen) -> None:
	screen.refresh()


@when("j'exporte l'écran de l'historique")
def export(screen: AirplayScreen, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
	def choose(_parent: QWidget, _offered: str, filters: list[str], _title: str = "") -> tuple[Path, str]:
		return tmp_path / "export", filters[0]

	monkeypatch.setattr(dialogs, "choose_export", choose)
	screen.export.click()


@then(parsers.re(r"l'écran de l'historique montre les titres (?P<titles>«.+)"))
def shows(screen: AirplayScreen, titles: str) -> None:
	column = [key for key, _title in screen.COLUMNS].index("title")
	shown_titles = [screen.model.index(row, column).data() for row in range(screen.model.rowCount())]
	assert shown_titles == NAME.findall(titles)


@then(parsers.parse("l'export est annoncé par « {text} », et aucun fichier n'est écrit"))
def not_exported(announced: list[str], tmp_path: Path, text: str) -> None:
	assert announced == [text]
	assert list(tmp_path.glob("export*")) == []
