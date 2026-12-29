"""Scénarios des sous-menus de l'antenne sur les doublures de leurs ports
(https://github.com/dascritch/machincast/issues/1159)."""

import pytest
from PySide6.QtWidgets import QMenu
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.interface import interruption
from machincast.interface.cuts_repository import Fallback, FeedStream
from machincast.interface.insertions_repository import Named
from machincast.interface.interruption import OnAirMenu, Requests
from machincast.interface.state import STOP, DisplayedSound, PlaybackState
from tests.doubles.cuts import InMemoryCuts
from tests.doubles.insertions import InMemoryInsertions
from tests.interface_steps import NAME

scenarios("on_air_menu.feature")

ONGOING = DisplayedSound(
	sound=1,
	stream=False,
	artist=None,
	title="Neige",
	event="Débat",
	location=None,
	start=None,
	duration=None,
	estimated_end=None,
	progress=None,
	healthy=True,
)


class Bench:
	"""Les doublures, l'antenne, et ce que les menus demandent."""

	def __init__(self) -> None:
		self.insertions = InMemoryInsertions()
		self.cuts = InMemoryCuts()
		self.state: PlaybackState = STOP
		self.plugin_entry = ""
		self.asked: list[object] = []
		self.menu = QMenu()

	def ask_plugins(self, point: str, data: dict[str, object]) -> list[tuple[str, object]]:
		assert point == interruption.CUT_MENU_POINT
		menu = data["menu"]
		assert isinstance(menu, QMenu)
		if self.plugin_entry != "":
			menu.addAction(self.plugin_entry)
		return []

	def note(self, *asked: object) -> None:
		self.asked.append(asked)

	def on_air(self) -> OnAirMenu:
		requests = Requests(self.note, self.note, self.note, self.note, self.note, self.note)
		return OnAirMenu(self.menu, self.insertions, self.ask_plugins, requests)


@pytest.fixture
def bench(qtbot: QtBot) -> Bench:
	made = Bench()
	qtbot.addWidget(made.menu)
	return made


def _texts(menu: QMenu) -> list[str]:
	"""Les entrées du menu, sans les guillemets d'un nom."""
	return [action.text().strip("« »") for action in menu.actions()]


# ─── Étant donné ───────────────────────────────────────────


@given(parsers.parse("les séquences « {first} » et « {second} » à insérer"))
def sequences(bench: Bench, first: str, second: str) -> None:
	bench.insertions.stored_sequences = [Named(1, first), Named(2, second)]


@given("la base ne répond plus aux menus de l'antenne")
def unreachable(bench: Bench) -> None:
	bench.insertions.error = "connexion perdue"
	bench.cuts.error = "connexion perdue"


@given(parsers.parse("un plugin qui ajoute « {entry} » au sous-menu « Couper »"))
def plugin(bench: Bench, entry: str) -> None:
	bench.plugin_entry = entry


@given(parsers.parse("le feed {feed:d}, suivi du stream {stream:d}, à l'antenne d'un sonore"))
def feed(bench: Bench, feed: int, stream: int) -> None:
	bench.cuts.streams[feed] = [FeedStream(stream, True)]
	bench.state = PlaybackState("playing", ongoing=ONGOING)


@given(parsers.parse("le secours « {name} »"))
def fallback(bench: Bench, name: str) -> None:
	bench.cuts.fallback = [Fallback(3, name)]


# ─── Quand ─────────────────────────────────────────────────


@when("les sous-menus de l'antenne se construisent", target_fixture="on_air")
def build(bench: Bench) -> OnAirMenu:
	return bench.on_air()


@when("j'ouvre le sous-menu des séquences à insérer", target_fixture="on_air")
def open_sequences(bench: Bench) -> OnAirMenu:
	built = bench.on_air()
	built.sequences.aboutToShow.emit()
	return built


@when(parsers.parse("j'y choisis « {text} »"))
def choose(on_air: OnAirMenu, text: str) -> None:
	on_air.sequences.actions()[_texts(on_air.sequences).index(text)].trigger()


@when(parsers.parse("je fais un clic droit sur le feed {feed:d}"))
def feed_menu(bench: Bench, feed: int) -> None:
	interruption.fill_feed(bench.menu, bench.state, bench.cuts, feed, "Direct", bench.note, bench.note)


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.re(r"ce sous-menu propose (?P<texts>«.+)"))
def proposes(on_air: OnAirMenu, texts: str) -> None:
	assert _texts(on_air.sequences) == NAME.findall(texts)


@then(parsers.parse("l'insertion de la séquence « {name} » est demandée"))
def inserted(bench: Bench, name: str) -> None:
	(sequence,) = [named for named in bench.insertions.stored_sequences if named.name == name]
	assert bench.asked == [("sequence", sequence.identifier, name)]


@then(parsers.parse("le sous-menu « Couper » a pour dernière entrée « {text} »"))
def last_entry(on_air: OnAirMenu, text: str) -> None:
	assert _texts(on_air.menus["cut"])[-1] == text


@then(parsers.parse("le menu du feed pré-écoute le stream {stream:d}, et propose de couper l'événement par lui"))
def feed_offers(bench: Bench, stream: int) -> None:
	preview, cut = bench.menu.actions()
	assert (cut.text(), cut.isEnabled()) == (interruption.CUT_EVENT_BY_FEED, True)
	preview.trigger()
	cut.trigger()
	assert bench.asked == [(stream,), (10, "Direct")]


@then("le menu du feed ne propose qu'une coupure, inactive")
def feed_offers_nothing(bench: Bench) -> None:
	(cut,) = bench.menu.actions()
	assert (cut.isEnabled(), cut.toolTip()) == (False, interruption.NO_STREAM)


@then(parsers.parse("les secours proposés sont « {name} »"))
def fallback_offered(bench: Bench, name: str) -> None:
	assert [event.name for event in interruption.read_fallback(bench.cuts)] == [name]


@then("aucun secours n'est proposé")
def no_fallback(bench: Bench) -> None:
	assert interruption.read_fallback(bench.cuts) == []
