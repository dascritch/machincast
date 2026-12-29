"""Scénarios de l'écran de l'antenne sur la doublure de son port (https://github.com/dascritch/machincast/issues/1159)."""

from collections.abc import Iterator
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from PySide6.QtCore import Qt
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.clock import FixedClock
from machincast.interface.default_screen import DefaultScreen
from machincast.interface.on_air_ports import OnAirPorts
from machincast.interface.on_air_repository import StoredPlan
from machincast.interface.plays_repository import DisplayedPlay
from machincast.interface.state import DisplayedSound, PlaybackState
from tests.airplay_steps import a
from tests.doubles.cuts import InMemoryCuts
from tests.doubles.insertions import InMemoryInsertions
from tests.doubles.on_air import InMemoryOnAir
from tests.doubles.sound_ports import in_memory_sound_ports

scenarios("on_air_screen.feature")

SECOND, MINUTE = timedelta(seconds=1), timedelta(minutes=1)
SOUND = 5
PLAN = StoredPlan(MINUTE, SECOND, None, True, None, None, True, {}, [])


@pytest.fixture
def repository() -> InMemoryOnAir:
	return InMemoryOnAir()


def _play(start: datetime) -> DisplayedPlay:
	return DisplayedPlay(start, start + SECOND, SECOND, None, "Neige", None, None, None, without_incident=True)


def _no_answer(_point: str, _data: dict[str, object]) -> list[tuple[str, object]]:
	return []


@pytest.fixture
def screen(repository: InMemoryOnAir, qtbot: QtBot, tmp_path: Path) -> Iterator[DefaultScreen]:
	ports = OnAirPorts(repository, InMemoryCuts(), InMemoryInsertions(), _no_answer)
	opened = DefaultScreen(
		ports, tmp_path / "absente.sock", FixedClock(a("19:00")), sound_ports=in_memory_sound_ports()
	)
	qtbot.addWidget(opened)
	yield opened
	opened.close()


@given(
	parsers.parse(
		"l'écran de l'antenne, et {count:d} passages depuis le lancement de la diffusion, le premier à {schedule}"
	)
)
def opened_screen(repository: InMemoryOnAir, screen: DefaultScreen, count: int, schedule: str) -> None:
	launched = a(schedule)
	repository.launched = launched
	repository.plays = [_play(launched - MINUTE), *(_play(launched + rank * MINUTE) for rank in range(count))]
	repository.plans[(SOUND, None)] = PLAN
	screen.refresh_airplay()


@when("la base ne répond plus à l'écran de l'antenne")
def unreachable(repository: InMemoryOnAir) -> None:
	repository.error = "connexion perdue"


@when("la base répond de nouveau à l'écran de l'antenne")
def reachable(repository: InMemoryOnAir) -> None:
	repository.error = ""


@when(parsers.parse("la diffusion joue un nouveau sonore à {schedule}"))
def playing(screen: DefaultScreen, schedule: str) -> None:
	start = a(schedule)
	sound = DisplayedSound(
		SOUND, False, None, "Pluie", None, "/srv/pluie.flac", start, 60.0, start + MINUTE, 0.0, None, position=0.0
	)
	screen.show_state(PlaybackState("playing", ongoing=sound))


@then(parsers.parse("l'écran de l'antenne montre {count:d} passages"))
def shows(screen: DefaultScreen, count: int) -> None:
	title = [key for key, _heading in screen.AIRPLAY_COLUMNS].index("title")
	assert len(screen.sounds_model.findItems("Neige", Qt.MatchFlag.MatchExactly, title)) == count


@then("la frise de l'écran de l'antenne n'a pas de plan")
def without_plan(screen: DefaultScreen) -> None:
	assert screen.ongoing_timeline.plan is None


@then(parsers.parse("la frise de l'écran de l'antenne commence le sonore à {seconds:d} seconde"))
def with_plan(screen: DefaultScreen, seconds: int) -> None:
	plan = screen.ongoing_timeline.plan
	assert plan is not None
	assert plan.part()[0] == seconds
