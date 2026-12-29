"""Scénarios de la fenêtre « Vérifier la grille » sur la doublure de son port
(https://github.com/dascritch/machincast/issues/1159)."""

import re
from datetime import date, datetime

import pytest
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.clock import FixedClock
from machincast.interface import dialogs, grid_check
from machincast.interface.grid_check import GridCheckWindow, Remnant
from machincast.interface.grid_check_repository import CancelledSession
from machincast.shared.grid import Event, Priority
from tests.doubles.grid import InMemoryGrid
from tests.doubles.grid_check import InMemoryGridCheck

scenarios("grid_check_window.feature")

IDENTIFIER = 4
MONDAY = 0


class Bench:
	"""La doublure, l'heure, la grille, ce que répond le plugin, et les relectures de la grille demandées."""

	def __init__(self) -> None:
		self.checks = InMemoryGridCheck()
		self.now = datetime(2026, 10, 19, 12).astimezone()
		self.grid = InMemoryGrid()
		self.answers: list[tuple[str, object]] = []
		self.modified = 0

	def ask_plugins(self, point: str, data: dict[str, object]) -> list[tuple[str, object]]:
		assert (point, data) == (grid_check.POINT, {"now": self.now})
		return self.answers

	def reread_grid(self) -> None:
		self.modified += 1


@pytest.fixture
def bench() -> Bench:
	return Bench()


def _days(text: str) -> list[CancelledSession]:
	return [CancelledSession(IDENTIFIER, date.fromisoformat(day)) for day in re.findall(r"\d{4}-\d\d-\d\d", text)]


# ─── Étant donné ───────────────────────────────────────────


@given(parsers.parse("la vérification de la grille le lundi « {moment} », de l'émission « {name} » du lundi"))
def grid(bench: Bench, moment: str, name: str) -> None:
	bench.now = datetime.fromisoformat(moment).astimezone()
	start = datetime(2026, 10, 5, 18)
	show = Event(IDENTIFIER, name, Priority.SHOW, start, start.replace(hour=19), frozenset({MONDAY}), start)
	bench.grid = InMemoryGrid([show])


@given(parsers.parse("la session de « Débat » annulée le « {day} »"))
def cancelled(bench: Bench, day: str) -> None:
	bench.checks.cancelled += _days(day)


@given(parsers.parse("un plugin qui signale le reste « {label} »"))
def plugin_remnant(bench: Bench, label: str) -> None:
	remnants: list[Remnant] = []
	remnants.append(Remnant(label, remnants.clear))
	bench.answers = [("essai", remnants)]


@given(parsers.parse("un plugin qui signale le reste « {label} », impossible à retirer"))
def stubborn_remnant(bench: Bench, label: str) -> None:
	def fail() -> None:
		raise ZeroDivisionError

	bench.answers = [("essai", [Remnant(label, fail)])]


@given("un plugin qui répond n'importe quoi")
def nonsense(bench: Bench) -> None:
	bench.answers = [("essai", "n'importe quoi")]


# ─── Quand ─────────────────────────────────────────────────


@when("la fenêtre de vérification de la grille s'ouvre", target_fixture="opened")
def opens(bench: Bench, qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> GridCheckWindow:
	monkeypatch.setattr(dialogs, "confirm_action", lambda *_arguments: True)
	window = GridCheckWindow(bench.checks, bench.grid, bench.ask_plugins, FixedClock(bench.now))
	window.modified_grid.connect(bench.reread_grid)
	qtbot.addWidget(window)
	return window


@when("la base ne répond plus à la vérification")
def lose(bench: Bench) -> None:
	bench.checks.error = "connexion perdue"


@when("la base répond de nouveau à la vérification")
def recover(bench: Bench) -> None:
	bench.checks.error = ""


@when("je les retire")
def remove(opened: GridCheckWindow) -> None:
	opened.remove_button.click()


@when("je les retire, ce qui échoue")
def remove_in_vain(opened: GridCheckWindow) -> None:
	with pytest.raises(ZeroDivisionError):
		opened._confirm_removal()


# ─── Alors ─────────────────────────────────────────────────


def _remnants(opened: GridCheckWindow) -> list[str]:
	tree = opened.remnant_list
	return [tree.topLevelItem(row).text(0) for row in range(tree.topLevelItemCount())]


@then(parsers.re(r"elle montre les restes « (?P<labels>.+) »$"))
def shows(opened: GridCheckWindow, labels: str) -> None:
	assert _remnants(opened) == labels.split(" » et « ")


@then(parsers.parse("son cadre rouge dit « {text} »"))
def red_frame(opened: GridCheckWindow, text: str) -> None:
	assert (opened.error.isHidden(), opened.error.text()) == (False, text)


@then("elle n'a plus de cadre rouge")
def no_red_frame(opened: GridCheckWindow) -> None:
	assert opened.error.isHidden()


@then("elle ne montre rien, sans dire que la grille est propre")
def unknown(opened: GridCheckWindow) -> None:
	assert (_remnants(opened), opened.overlap_list.topLevelItemCount()) == ([], 0)
	assert (opened.no_remnant.isHidden(), opened.no_overlap.isHidden()) == (True, True)
	assert not opened.remove_button.isEnabled()


@then("elle ne montre plus aucun reste, et la grille est à relire")
def shows_none(bench: Bench, opened: GridCheckWindow) -> None:
	assert (_remnants(opened), bench.modified) == ([], 1)


@then(parsers.parse("il ne reste d'annulée que la session du « {day} »"))
def left(bench: Bench, day: str) -> None:
	assert bench.checks.cancelled == _days(day)


@then(parsers.re(r"les sessions du (?P<days>.+) sont toujours annulées, et la grille n'est pas à relire"))
def untouched(bench: Bench, days: str) -> None:
	assert (bench.checks.cancelled, bench.modified) == (_days(days), 0)
