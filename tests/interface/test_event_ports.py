"""Scénarios de la fiche d'un événement sur les doublures de ses ports
(https://github.com/dascritch/machincast/issues/1159)."""

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import replace
from datetime import date, datetime, timedelta

import pytest
from PySide6.QtCore import QTime
from PySide6.QtWidgets import QWidget
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.clock import FixedClock
from machincast.interface.card_ports import CardPorts
from machincast.interface.elements_repository import ListedBank, ListedSound
from machincast.interface.event_card import EventCard
from machincast.interface.event_ports import EventPorts
from machincast.interface.events_repository import StoredEvent
from machincast.interface.list_ports import ListPorts
from machincast.interface.lists import FALLBACK_NOT_LOCAL
from machincast.shared.grid import DAYS, NEVER, Event, Priority
from tests.doubles.card import InMemoryCard
from tests.doubles.deletion import InMemoryDeletion
from tests.doubles.elements import InMemoryElements
from tests.doubles.event_sessions import InMemoryEventSessions
from tests.doubles.events import InMemoryEvents
from tests.doubles.grid import InMemoryGrid
from tests.doubles.items import InMemoryItems
from tests.doubles.public_format import InMemoryPublicFormat
from tests.interface_steps import NAME

scenarios("event_ports.feature")

HOUR = timedelta(hours=1)
MONDAY = datetime(2026, 12, 28, 19).astimezone()
STREAM, BANK = 1, 2


class Placed(InMemoryEvents):
	"""Les événements, chacun à sa place dans la grille."""

	def __init__(self, grid: InMemoryGrid) -> None:
		super().__init__()
		self.grid = grid

	def update(self, identifier: int, event: StoredEvent) -> None:
		super().update(identifier, event)
		days = frozenset(DAYS.index(day) for day in event.days)
		self.grid.events[identifier] = Event(
			identifier, event.name, Priority(event.priority), event.start, event.end, days, NEVER
		)


class Written(InMemoryCard):
	"""L'enregistrement d'un bloc : refusé, il ne laisse ni l'événement, ni sa place dans la grille."""

	def __init__(self, events: Placed) -> None:
		super().__init__()
		self.events = events

	def exists(self, identifier: int) -> bool:
		return identifier in self.events.events

	def name_taken(self, name: str) -> bool:
		return self.events.name_taken(name, None)

	def row(self, identifier: int) -> dict[str, object]:
		return {"id": identifier}

	@contextmanager
	def together(self) -> Iterator[None]:
		events, grid = dict(self.events.events), dict(self.events.grid.events)
		try:
			yield
		except BaseException:
			self.events.events, self.events.grid.events = events, grid
			raise


class Bench:
	def __init__(self) -> None:
		self.grid = InMemoryGrid()
		self.events = Placed(self.grid)
		self.elements = InMemoryElements()
		self.sessions = InMemoryEventSessions(self.grid)
		self.chosen: list[int] = []
		self.original: dict[str, StoredEvent] = {}
		"""Les événements, par nom, avant toute modification."""
		self.now = MONDAY

	def choose(self, _parent: QWidget, _category: str, _remark: str) -> list[int]:
		return self.chosen

	def ports(self) -> EventPorts:
		card = CardPorts(Written(self.events), InMemoryDeletion(), lambda *_asked: [], lambda *_told: None, self.choose)
		list_ = ListPorts(InMemoryItems(), self.elements)
		return EventPorts(card, self.events, list_, self.sessions, self.grid, InMemoryPublicFormat())

	def add(self, event: StoredEvent) -> int:
		self.original[event.name] = event
		return self.events.insert(event)

	def identifier(self, name: str) -> int:
		(found,) = [identifier for identifier, event in self.events.events.items() if event.name == name]
		return found


@pytest.fixture
def bench() -> Bench:
	return Bench()


def _instant(text: str) -> datetime:
	return datetime.fromisoformat(text).astimezone()


def _opened(bench: Bench, qtbot: QtBot, identifier: int | None) -> EventCard:
	card = EventCard(bench.ports(), identifier, FixedClock(bench.now))
	qtbot.addWidget(card)
	return card


def _fallback(name: str) -> StoredEvent:
	return StoredEvent(name, None, "fallback", None, None, [], None, "replay", None, None)


# ─── Étant donné ───────────────────────────────────────────


@given("il est en mémoire le mardi 29 décembre 2026 à 10:00")
def now(bench: Bench) -> None:
	bench.now = datetime(2026, 12, 29, 10).astimezone()


@given(parsers.re(r"en mémoire, le secours « (?P<name>[^»]+) »$"))
def fallback(bench: Bench, name: str) -> None:
	bench.add(_fallback(name))


@given(parsers.parse("en mémoire, le secours « {name} », des streams « {first} » et « {second} »"))
def designated(bench: Bench, name: str, first: str, second: str) -> None:
	bench.events.rescued = {bench.add(_fallback(name)): [first, second]}


@given(
	parsers.parse(
		"en mémoire, l'émission « {name} », le lundi de 19:00 à 20:00, qui finit sur le secours « {fallback} »"
	)
)
def show(bench: Bench, name: str, fallback: str) -> None:
	end = bench.identifier(fallback)
	bench.add(StoredEvent(name, None, "show", MONDAY, MONDAY + HOUR, ["monday"], None, "fallback", end, None))


@given(parsers.parse("en mémoire, le stream « {stream} », et la banque « {bank} » qui en a un"))
def streams(bench: Bench, stream: str, bank: str) -> None:
	bench.elements.sounds = [ListedSound(STREAM, None, stream, None, "https://flux.exemple/direct")]
	bench.elements.banks = [ListedBank(BANK, bank, "random", no_repeat=False)]
	bench.events.streams |= {"sound": {STREAM}, "bank": {BANK}}


@given(parsers.parse("en mémoire, la session du {day} de « {name} » est sautée"))
def skipped(bench: Bench, day: str, name: str) -> None:
	identifier = bench.identifier(name)
	event = bench.grid.events[identifier]
	bench.grid.events[identifier] = replace(event, skipped_list=frozenset({date.fromisoformat(day)}))


# ─── Quand ─────────────────────────────────────────────────


@when(parsers.parse("la fiche en mémoire de l'événement « {name} » s'ouvre"), target_fixture="card")
def opened(bench: Bench, qtbot: QtBot, name: str) -> EventCard:
	return _opened(bench, qtbot, bench.identifier(name))


@when(parsers.parse("la fiche en mémoire copie l'événement « {name} »"), target_fixture="card")
def copied(bench: Bench, qtbot: QtBot, name: str) -> EventCard:
	card = _opened(bench, qtbot, None)
	card.copy(bench.identifier(name))
	return card


@when(
	parsers.parse("une fiche en mémoire s'ouvre pour l'événement « {name} », du « {start} » au « {end} »"),
	target_fixture="card",
)
def new(bench: Bench, qtbot: QtBot, name: str, start: str, end: str) -> EventCard:
	card = _opened(bench, qtbot, None)
	card.ui.internal_name.setText(name)
	card.plan(_instant(start), _instant(end))
	return card


@when(parsers.parse("je programme la fiche en mémoire du « {start} » au « {end} »"))
def planned(card: EventCard, start: str, end: str) -> None:
	card.plan(_instant(start), _instant(end))


@when(parsers.parse("je fais finir la fiche en mémoire à « {hour} »"))
def ending(card: EventCard, hour: str) -> None:
	card.ui.end.setTime(QTime.fromString(hour, "HH:mm"))


@when(parsers.parse("je nomme l'événement « {name} » dans la fiche en mémoire"))
def named(card: EventCard, name: str) -> None:
	card.ui.internal_name.setText(name)


@when(parsers.parse("je choisis la priorité « {priority} » dans la fiche en mémoire"))
def prioritised(card: EventCard, priority: str) -> None:
	(index,) = [
		index
		for index in range(card.ui.priority.count())
		if card.ui.priority.itemText(index).casefold() == priority.casefold()
	]
	card.ui.priority.setCurrentIndex(index)


@when(parsers.re(r"j'ajoute en mémoire (?P<kind>la banque|le stream) « [^»]+ » à la liste de l'événement$"))
def added(bench: Bench, card: EventCard, kind: str) -> None:
	element, button = {"la banque": (BANK, card.ui.add_banks), "le stream": (STREAM, card.ui.add_sounds)}[kind]
	bench.chosen = [element]
	button.click()


@when("je rétablis la session depuis la fiche en mémoire")
def reinstated(card: EventCard) -> None:
	assert card.reinstate_session.isEnabled(), card.reinstate_session.toolTip()
	card.reinstate_session.click()


@when(parsers.parse("la base en mémoire des événements ne répond plus, « {error} »"))
def lost(bench: Bench, error: str) -> None:
	bench.events.error = error


@when("j'enregistre la fiche en mémoire de l'événement")
def saved(card: EventCard) -> None:
	card.save()


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.parse("l'événement « {name} » n'a pas changé en mémoire"))
def unchanged(bench: Bench, name: str) -> None:
	assert bench.events.events[bench.identifier(name)] == bench.original[name]


@then(
	parsers.re(
		r"l'événement « (?P<name>[^»]+) » a en mémoire le début « (?P<start>[^»]+) », la fin « (?P<end>[^»]+) »,"
		r" (?:aucun jour|le jour « (?P<day>[^»]+) »), et le secours « (?P<fallback>[^»]+) »$"
	)
)
def scheduled(bench: Bench, name: str, start: str, end: str, day: str | None, fallback: str) -> None:
	event = bench.events.events[bench.identifier(name)]
	assert (event.start, event.end) == (_instant(start), _instant(end))
	assert event.days == [found for found in (day,) if found is not None]
	assert (event.end_of_list, event.end_fallback) == ("fallback", bench.identifier(fallback))


@then("la fiche en mémoire dit « le lendemain »")
def next_day(card: EventCard) -> None:
	assert not card.next_day.isHidden()
	assert card.next_day.text() == "le lendemain"


@then(parsers.re(r"la fiche en mémoire de l'événement dit en erreur « (?P<text>.+) »$"))
def error(card: EventCard, text: str) -> None:
	assert not card.error.isHidden()
	assert card.error.text() == text


@then(parsers.re(r"les événements en mémoire sont (?P<names>«.+)"))
def all_events(bench: Bench, names: str) -> None:
	assert [event.name for event in bench.events.events.values()] == NAME.findall(names)
	assert [event.name for event in bench.grid.events.values()] == NAME.findall(names)


@then(parsers.re(r"le secours d'un stream tombé (?P<answer>se choisit|ne se choisit pas) dans la fiche en mémoire$"))
def stream_fallback(card: EventCard, answer: str) -> None:
	assert card.ui.stream_fallback.isEnabled() is (answer == "se choisit")


@then("la fiche en mémoire de l'événement avertit qu'une perte du réseau tairait le secours")
def not_local(card: EventCard) -> None:
	assert FALLBACK_NOT_LOCAL in card.warning.text()


@then(parsers.parse("la fiche en mémoire annonce la session du « {moment} »"))
def announced(card: EventCard, moment: str) -> None:
	assert not card.skipped_session.isHidden()
	assert moment in card.session_text.text()


@then("la fiche en mémoire n'annonce plus de session")
def silent(card: EventCard) -> None:
	assert card.skipped_session.isHidden()


@then("aucune session n'est sautée en mémoire")
def none_skipped(bench: Bench) -> None:
	assert [event.name for event in bench.grid.events.values() if event.skipped_list] == []


@then(parsers.parse("la fiche en mémoire a toujours le nom « {name} »"))
def still_named(card: EventCard, name: str) -> None:
	assert card.ui.internal_name.text() == name
