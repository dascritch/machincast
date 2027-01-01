"""Scénarios de l'écran de la simulation sur la doublure de son port (https://github.com/dascritch/machincast/issues/1159)."""

from datetime import UTC, datetime
from pathlib import Path

import pytest
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.clock import FixedClock
from machincast.interface.default_screen import EVENT_COLUMN, ITEM
from machincast.interface.lists import WORDS
from machincast.interface.simulation import SimulationScreen
from tests.doubles.search import InMemorySearch
from tests.doubles.simulated_events import InMemorySimulatedEvents

scenarios("simulation_screen.feature")

IDENTIFIER = 7


@pytest.fixture
def repository() -> InMemorySimulatedEvents:
	return InMemorySimulatedEvents()


def _event_item(screen: SimulationScreen, name: str) -> object:
	"""Ce que mène à ouvrir la cellule de l'événement du passage de ce nom."""
	(found,) = screen.model.findItems(name, column=EVENT_COLUMN)
	return found.data(ITEM)


@given(parsers.parse("l'événement « {name} » en base, pour l'écran de la simulation"))
def event(repository: InMemorySimulatedEvents, name: str) -> None:
	repository.events[name] = IDENTIFIER


@given("la base ne répond plus à l'écran de la simulation")
def unreachable(repository: InMemorySimulatedEvents) -> None:
	repository.error = "connexion perdue"


@when(
	parsers.parse("l'écran de la simulation lit un passage de « {first} » et un autre de « {second} »"),
	target_fixture="screen",
)
def read(
	repository: InMemorySimulatedEvents, qtbot: QtBot, tmp_path: Path, first: str, second: str
) -> SimulationScreen:
	path = tmp_path / "simulation.csv"
	path.write_text(
		"start;end;duration;artist;title;location;event;sequence;bank;without_incident;public_text\n"
		f"2026-11-23 18:00:00;2026-11-23 18:01:00;00:01:00;;Titre;/srv/titre.flac;{first};;;yes;\n"
		f"2026-11-23 18:01:00;2026-11-23 18:02:00;00:01:00;;Titre;/srv/titre.flac;{second};;;yes;\n",
		encoding="utf-8-sig",
	)
	opened = SimulationScreen(
		FixedClock(datetime(2026, 11, 23, 12, tzinfo=UTC)), None, repository, InMemorySearch(WORDS)
	)
	qtbot.addWidget(opened)
	assert opened._read(path) == 2
	return opened


@then(parsers.parse("le passage de « {name} » mène à son événement"))
def leads(screen: SimulationScreen, name: str) -> None:
	assert _event_item(screen, name) == ("event", IDENTIFIER, name)


@then(parsers.parse("le passage de « {name} » ne mène à rien"))
def leads_nowhere(screen: SimulationScreen, name: str) -> None:
	assert _event_item(screen, name) is None
