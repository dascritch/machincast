"""Scénarios de la fenêtre principale sur les doublures de tous ses ports
(https://github.com/dascritch/machincast/issues/1159)."""

from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import pytest
from PySide6.QtWidgets import QWidget
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.clock import FixedClock
from machincast.interface import dialogs, lists, lost_database
from machincast.interface.bank_ports import BankPorts
from machincast.interface.banks_repository import StoredBank
from machincast.interface.calendar_ports import CalendarPorts
from machincast.interface.card_ports import CardPorts
from machincast.interface.event_ports import EventPorts
from machincast.interface.feed_ports import FeedPorts
from machincast.interface.group_ports import GroupPorts
from machincast.interface.list_ports import ListPorts
from machincast.interface.main_ports import ActionsPorts, CardsPorts, MainPorts, TabsPorts, WindowsPorts
from machincast.interface.on_air_ports import OnAirPorts
from machincast.interface.sequence_ports import SequencePorts
from machincast.interface.sound_card_ports import SoundCardPorts
from machincast.interface.window import MainWindow
from tests.database_fixtures import configuration_test
from tests.doubles.account_sessions import InMemoryAccountSessions
from tests.doubles.accounts import InMemoryAccounts
from tests.doubles.authenticators import InMemoryAuthenticators
from tests.doubles.background import InMemoryBackground
from tests.doubles.bank_sounds import InMemoryBankSounds
from tests.doubles.banks import InMemoryBanks
from tests.doubles.calendar import InMemoryCalendar
from tests.doubles.card import InMemoryCard
from tests.doubles.cuts import InMemoryCuts
from tests.doubles.database_link import InMemoryDatabaseLink
from tests.doubles.deletion import InMemoryDeletion
from tests.doubles.elements import InMemoryElements
from tests.doubles.enablings import InMemoryEnablings
from tests.doubles.event_sessions import InMemoryEventSessions
from tests.doubles.events import InMemoryEvents
from tests.doubles.feeds import InMemoryFeeds
from tests.doubles.fine_settings import InMemoryFineSettings
from tests.doubles.grid import InMemoryGrid
from tests.doubles.grid_check import InMemoryGridCheck
from tests.doubles.groups import InMemoryGroups
from tests.doubles.incidents import InMemoryIncidents
from tests.doubles.input_feeds import InMemoryInputFeeds
from tests.doubles.insertions import InMemoryInsertions
from tests.doubles.items import InMemoryItems
from tests.doubles.kinds import InMemoryKinds
from tests.doubles.maintenance import InMemoryMaintenance
from tests.doubles.on_air import InMemoryOnAir
from tests.doubles.plays import InMemoryPlays
from tests.doubles.presence import InMemoryPresence
from tests.doubles.preview import InMemoryPreview
from tests.doubles.public_format import InMemoryPublicFormat
from tests.doubles.remote_connections import InMemoryRemoteConnections
from tests.doubles.saved_views import InMemorySavedViews
from tests.doubles.search import InMemorySearch
from tests.doubles.sequences import InMemorySequences
from tests.doubles.simulated_events import InMemorySimulatedEvents
from tests.doubles.sound_checks import InMemorySoundChecks
from tests.doubles.sound_ports import in_memory_sound_ports
from tests.doubles.sound_states import InMemorySoundStates
from tests.doubles.sound_uses import InMemorySoundUses
from tests.doubles.sounds import InMemorySounds
from tests.interface_steps import NAME

scenarios("main_ports.feature")

CLOCK = FixedClock(datetime(2026, 12, 29, 15).astimezone())
ERASED = 999


@dataclass
class Bench:
	banks: InMemoryBanks = field(default_factory=InMemoryBanks)
	bank_card: InMemoryCard = field(default_factory=InMemoryCard)
	groups: InMemoryGroups = field(default_factory=InMemoryGroups)
	background: InMemoryBackground = field(default_factory=InMemoryBackground)
	chosen: list[int] = field(default_factory=list)
	link: InMemoryDatabaseLink = field(default_factory=InMemoryDatabaseLink)
	opened: MainWindow | None = None

	def window(self) -> MainWindow:
		assert self.opened is not None
		return self.opened

	def choose(self, _parent: QWidget, _category: str, _remark: str, _among: list[int] | None = None) -> list[int]:
		return self.chosen

	def ports(self) -> MainPorts:
		grid = InMemoryGrid()
		calendar = CalendarPorts(InMemoryCalendar(grid), grid, InMemoryEventSessions(grid), self.ask)
		return MainPorts(self._cards(calendar), self._tabs(calendar), self._windows(), self._actions())

	def ask(self, _point: str, _data: dict[str, object]) -> list[tuple[str, object]]:
		return []

	def _card(self, card: InMemoryCard) -> CardPorts:
		return CardPorts(card, InMemoryDeletion(), self.ask, lambda *_told: None, self.choose)

	def _cards(self, calendar: CalendarPorts) -> CardsPorts:
		list_ = ListPorts(InMemoryItems(), InMemoryElements())
		states, public_format = InMemorySoundStates(), InMemoryPublicFormat()
		return CardsPorts(
			EventPorts(
				self._card(InMemoryCard()), InMemoryEvents(), list_, calendar.sessions, calendar.grid, public_format
			),
			SequencePorts(self._card(InMemoryCard()), InMemorySequences(), list_, public_format),
			BankPorts(self._card(self.bank_card), self.banks, InMemoryBankSounds(), states, public_format),
			SoundCardPorts(
				self._card(InMemoryCard()), InMemorySounds(), InMemorySoundUses(), states, in_memory_sound_ports()
			),
			FeedPorts(self._card(InMemoryCard()), InMemoryFeeds()),
		)

	def _tabs(self, calendar: CalendarPorts) -> TabsPorts:
		on_air = OnAirPorts(InMemoryOnAir(), InMemoryCuts(), InMemoryInsertions(), self.ask)
		return TabsPorts(
			create_list=lambda source: lists.List(source, InMemorySearch(lists.WORDS)),
			searches=InMemorySearch(lists.WORDS),
			calendar=calendar,
			on_air=lambda _metadata: on_air,
			plays=lambda _metadata: InMemoryPlays(),
			incidents=InMemoryIncidents(),
			simulated_events=InMemorySimulatedEvents(),
			saved_views=InMemorySavedViews(),
			accounts=InMemoryAccounts(),
			account_sessions=InMemoryAccountSessions(),
			authenticators=InMemoryAuthenticators(),
			kinds=InMemoryKinds(),
			presence=InMemoryPresence(),
		)

	def _windows(self) -> WindowsPorts:
		maintenance = InMemoryMaintenance()
		return WindowsPorts(
			preview=InMemoryPreview(),
			fine_settings=InMemoryFineSettings(),
			directories=maintenance,
			external_backup=maintenance,
			deleted=maintenance,
			indexing_status=maintenance,
			grid_check=InMemoryGridCheck(),
			public_format=InMemoryPublicFormat(),
		)

	def _actions(self) -> ActionsPorts:
		states = InMemorySoundStates()
		return ActionsPorts(
			groups=GroupPorts(self.groups, states, InMemoryEnablings(states), InMemoryCard()),
			choose=self.choose,
			cuts=InMemoryCuts(),
			insertions=InMemoryInsertions(),
			remote_connections=InMemoryRemoteConnections(),
			background=self.background,
			input_feeds=InMemoryInputFeeds(),
			sound_checks=InMemorySoundChecks(),
			ask_plugins=self.ask,
			link=self.link,
		)


@pytest.fixture
def bench() -> Iterator[Bench]:
	bench = Bench()
	yield bench
	# Une demande laissée sans réponse par le scénario se termine avec lui.
	bench.link.answer.set()


# ─── Étant donné ───────────────────────────────────────────


@given(parsers.parse("la banque « {name} » dans la doublure"))
def bank(bench: Bench, name: str) -> None:
	identifier = bench.banks.insert(StoredBank(name, None, "random", None, no_repeat=False))
	bench.bank_card.names[identifier] = name
	bench.groups.names[identifier] = name
	bench.groups.banks[identifier] = []


# ─── Quand ─────────────────────────────────────────────────


@when("la fenêtre s'ouvre sans base de données")
def opening(bench: Bench, qtbot: QtBot, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setattr(lost_database, "RETRY", 0.01)
	bench.opened = MainWindow(
		bench.ports(),
		tmp_path / "lecture.sock",
		CLOCK,
		audio=configuration_test().audio,
		sound_ports=in_memory_sound_ports(),
		offered=frozenset({"simulation", "api", "feeds"}),
	)
	qtbot.addWidget(bench.opened)
	bench.opened.show()
	qtbot.waitExposed(bench.opened)
	bench.opened.offer_to_launching()


@when(parsers.parse("j'y ouvre une nouvelle fiche « {category} »"))
def new_card(bench: Bench, category: str) -> None:
	bench.window()._open_card(category, None)


@when(parsers.parse("les onglets retenus y sont ceux de la banque « {name} », et d'une banque effacée"))
def retained(bench: Bench, name: str) -> None:
	(identifier,) = [number for number, known in bench.bank_card.names.items() if known == name]
	for number in (ERASED, identifier):
		bench.window()._reopen(f"card:bank:{number}")


@when(parsers.parse("la doublure des fiches ne répond plus, et j'y rouvre l'onglet fermé de la banque « {name} »"))
def reopen_without_database(bench: Bench, name: str) -> None:
	(identifier,) = [number for number, known in bench.bank_card.names.items() if known == name]
	bench.bank_card.error = "connexion perdue"
	bench.window().tab_manager._reopen_closed(f"card:bank:{identifier}")


@when(parsers.re(r"j'y ouvre les onglets (?P<titles>«.+»)$"))
def on_demand(bench: Bench, titles: str) -> None:
	openers = {
		"Simulation": bench.window()._open_simulation,
		"Airplay": bench.window()._open_airplay,
		"API": bench.window()._open_api,
	}
	for title in NAME.findall(titles):
		openers[title]()


@when(parsers.parse("j'y choisis d'ajouter le sonore {sound:d} à la banque « {name} »"))
def add_to_bank(bench: Bench, monkeypatch: pytest.MonkeyPatch, sound: int, name: str) -> None:
	monkeypatch.setattr(dialogs, "confirm_action", lambda *_question: True)
	bench.chosen = [number for number, known in bench.groups.names.items() if known == name]
	(sounds,) = [list_ for list_ in bench.window().tab_manager.lists if list_.source.category == "sound"]
	bench.window()._act(sounds, "ajouter", [sound])


@when("la doublure perd la base")
@when("la doublure perd la base, sans répondre à une nouvelle connexion")
def lose(bench: Bench) -> None:
	bench.link.cut = True
	bench.link.answer.clear()
	bench.window().lost_database.look()


@when("la doublure répond enfin")
def answer(bench: Bench) -> None:
	bench.link.answer.set()


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.re(r"la fenêtre annonce « (?P<text>.+) »$"))
def announced(bench: Bench, text: str) -> None:
	assert bench.window().statusBar().currentMessage() == text


@then(parsers.parse("le fil musical « {name} » est dans la doublure"))
def background(bench: Bench, name: str) -> None:
	assert list(bench.background.backgrounds) == [name]


@then(parsers.parse("l'onglet ouvert s'y intitule « {title} »"))
def tab_title(bench: Bench, title: str) -> None:
	tabs = bench.window().ui.tabs
	assert bench.window().tab_manager.full_title(tabs.currentIndex()) == title


@then(parsers.parse("une seule fiche y est ouverte, « {title} »"))
def one_card(bench: Bench, title: str) -> None:
	assert [card.title() for card in bench.window().cards()] == [title]


@then(parsers.re(r"ses onglets comptent (?P<titles>«.+»)$"))
def tabs_there(bench: Bench, titles: str) -> None:
	manager, count = bench.window().tab_manager, bench.window().ui.tabs.count()
	assert set(NAME.findall(titles)) <= {manager.full_title(index) for index in range(count)}


@then("la doublure n'a reçu qu'une demande, et le cadre rouge reste")
def one_attempt(bench: Bench, qtbot: QtBot) -> None:
	qtbot.waitUntil(lambda: bench.link.attempts > 0)
	bench.window().lost_database.look()
	assert (bench.link.attempts, bench.window().lost_database.frame.isVisible()) == (1, True)


@then(parsers.parse("le cadre rouge y disparaît, et la fenêtre annonce « {text} »"))
def found_again(bench: Bench, qtbot: QtBot, text: str) -> None:
	qtbot.waitUntil(bench.window().lost_database.frame.isHidden)
	assert bench.window().statusBar().currentMessage() == text


@then(parsers.parse("le cadre rouge y dit « {text} »"))
def red_frame(bench: Bench, text: str) -> None:
	frame = bench.window().lost_database.frame
	assert (frame.isVisible(), frame.text()) == (True, text)
