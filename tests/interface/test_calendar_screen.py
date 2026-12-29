"""Scénarios de l'écran du calendrier sur les doublures de ses ports
(https://github.com/dascritch/machincast/issues/1159)."""

from datetime import date, datetime, timedelta

import pytest
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.clock import FixedClock
from machincast.interface import calendar as screen_module
from machincast.interface import dialogs, error_frame
from machincast.interface.calendar import Block, Calendar
from machincast.interface.calendar_ports import CalendarPorts
from machincast.shared.grid import NEVER, Event, Priority, wall_hour
from tests.doubles.calendar import InMemoryCalendar
from tests.doubles.event_sessions import InMemoryEventSessions
from tests.doubles.grid import InMemoryGrid

scenarios("calendar_screen.feature")

HOUR = timedelta(hours=1)
MONDAY_AND_THURSDAY = frozenset({0, 3})


class Bench:
	"""Les doublures du calendrier, et ce qu'il annonce."""

	def __init__(self) -> None:
		self.grid = InMemoryGrid()
		self.calendar = InMemoryCalendar(self.grid)
		self.sessions = InMemoryEventSessions(self.grid)
		self.announced: list[str] = []

	def ask_plugins(self, _point: str, _data: dict[str, object]) -> list[tuple[str, object]]:
		return []

	def ports(self) -> CalendarPorts:
		return CalendarPorts(self.calendar, self.grid, self.sessions, self.ask_plugins)


@pytest.fixture
def bench() -> Bench:
	return Bench()


def _block(screen: Calendar, day: str) -> Block:
	(block,) = [found for found in screen.blocks() if found.day == date.fromisoformat(day)]
	return block


# ─── Étant donné ───────────────────────────────────────────


@given(
	parsers.parse(
		"le calendrier du mardi « {now} », et l'émission « {name} » du lundi et du jeudi à {schedule}, d'une heure"
	),
	target_fixture="screen",
)
def opened(bench: Bench, qtbot: QtBot, now: str, name: str, schedule: str) -> Calendar:
	start = datetime.fromisoformat(f"2026-10-05 {schedule}").astimezone()
	bench.grid.events[4] = Event(4, name, Priority.SHOW, start, start + HOUR, MONDAY_AND_THURSDAY, NEVER)
	screen = Calendar(bench.ports(), FixedClock(datetime.fromisoformat(now).astimezone()))
	screen.announces.connect(bench.announced.append)
	qtbot.addWidget(screen)
	screen.show()
	return screen


@given(parsers.parse("le moment « {moment} », que je choisirai à l'écran du calendrier"))
def moment(monkeypatch: pytest.MonkeyPatch, moment: str) -> None:
	def choose(*_arguments: object, beside: object) -> datetime:
		return datetime.fromisoformat(moment)

	monkeypatch.setattr(dialogs, "choose_moment", choose)


# ─── Quand ─────────────────────────────────────────────────


@when("la base ne répond plus à l'écran du calendrier")
def unreachable(bench: Bench) -> None:
	bench.calendar.error = "connexion perdue"


@when("la base répond de nouveau à l'écran du calendrier")
def reachable(bench: Bench) -> None:
	bench.calendar.error = ""


@when("je passe à la semaine suivante à l'écran du calendrier")
def following(screen: Calendar) -> None:
	screen.following.click()


@when("l'écran du calendrier se relit")
def refreshed(screen: Calendar) -> None:
	screen.refresh()


@when("je choisis la semaine type à l'écran du calendrier")
def typical(screen: Calendar) -> None:
	screen.view.activated.emit(screen.view.findData(screen_module.TYPICAL_VIEW))


@when(parsers.parse("je saute la session du « {day} » à l'écran du calendrier"))
def skip(screen: Calendar, day: str) -> None:
	screen.skip(_block(screen, day))


@when(parsers.parse("je rétablis la session du « {day} » à l'écran du calendrier"))
def reinstate(screen: Calendar, day: str) -> None:
	screen.reinstate(_block(screen, day))


@when(parsers.parse("je décale la session du « {day} » à l'écran du calendrier"))
def move(screen: Calendar, day: str) -> None:
	screen.move_session(_block(screen, day))


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.parse("l'écran du calendrier montre « {name} » le « {first} » et le « {second} »"))
def shows(screen: Calendar, name: str, first: str, second: str) -> None:
	assert screen.scrolling.isVisible()
	found = [(block.event.name, block.day.isoformat()) for block in screen.blocks()]
	assert found == [(name, first), (name, second)]


@then(parsers.parse("l'écran du calendrier dit « {text} », dans le cadre rouge d'une erreur, sans grille"))
def blocked(screen: Calendar, text: str) -> None:
	assert screen.error.isVisible()
	assert screen.error.text() == text
	assert error_frame.RED in screen.error.styleSheet()
	assert not screen.header.isVisible()
	assert not screen.scrolling.isVisible()


@then("l'écran du calendrier n'a plus d'erreur")
def readable(screen: Calendar) -> None:
	assert not screen.error.isVisible()


@then(parsers.parse("la session du « {day} » est sautée à l'écran du calendrier"))
def skipped(screen: Calendar, day: str) -> None:
	assert _block(screen, day).skipped


@then(parsers.parse("la session du « {day} » n'est pas sautée à l'écran du calendrier"))
def not_skipped(screen: Calendar, day: str) -> None:
	assert not _block(screen, day).skipped


@then(parsers.parse("l'écran du calendrier annonce « {text} »"))
def announces(bench: Bench, text: str) -> None:
	assert bench.announced[-1] == text


@then(parsers.parse("la copie « {name} » joue du « {start} » au « {end} »"))
def copied(bench: Bench, name: str, start: str, end: str) -> None:
	(copy,) = [event for event in bench.grid.events.values() if event.name == name]
	assert copy.start is not None
	assert copy.end is not None
	moments = (datetime.fromisoformat(start), datetime.fromisoformat(end))
	assert (wall_hour(copy.start), wall_hour(copy.end)) == moments
