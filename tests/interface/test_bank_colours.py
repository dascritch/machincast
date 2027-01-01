"""Scénarios du point de la couleur d'une banque (https://github.com/dascritch/machincast/issues/1312), sur les doublures des
ports. Le plugin des scénarios s'abonne aux plugins du binaire (machincast.plugins.active), que tests/conftest.py remet à
vide après chaque scénario."""

from collections.abc import Callable, Mapping
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from PySide6.QtCore import QModelIndex
from PySide6.QtGui import QBrush, QColor, QPalette
from PySide6.QtWidgets import QStyleOptionViewItem, QTableView
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast import plugins
from machincast.clock import FixedClock
from machincast.interface import lists, row_hover, search
from machincast.interface.default_screen import DefaultScreen, EventStripe
from machincast.interface.filters import Sieve
from machincast.interface.found_table import FoundTable, Layout
from machincast.interface.incidents import IncidentScreen
from machincast.interface.incidents_repository import Cited, LogEntry
from machincast.interface.on_air_ports import OnAirPorts
from machincast.interface.plays_repository import DisplayedPlay
from machincast.interface.plays_table import PlaysTable
from machincast.interface.search_repository import Found, FoundBank, FoundSound
from machincast.interface.simulation import SimulationScreen
from machincast.interface.state import DisplayedSound, PlaybackState
from machincast.interface.timeline import WaveShape
from machincast.interface.wave_tint import POINT, WaveTint
from machincast.shared.colours import BANK_COLOUR
from tests.airplay_steps import a
from tests.doubles.cuts import InMemoryCuts
from tests.doubles.incidents import InMemoryIncidents
from tests.doubles.insertions import InMemoryInsertions
from tests.doubles.on_air import InMemoryOnAir
from tests.doubles.search import InMemorySearch
from tests.doubles.simulated_events import InMemorySimulatedEvents
from tests.doubles.sound_ports import in_memory_sound_ports
from tests.timeline_drawing import drawn_image
from tests.wave_tint_steps import HEIGHT, Trial, dominant, timeline_of

scenarios("bank_colours.feature")

SECOND = timedelta(seconds=1)


@given(
	parsers.re(
		r"un plugin qui colore la banque « (?P<bank>[^»]+) » en « (?P<colour>[^»]+) »(?P<timeline>, frise comprise)?$"
	)
)
def colouring_plugin(bank: str, colour: str, timeline: str | None) -> None:
	def answer(data: Mapping[str, Any]) -> str | None:
		if (data["bank"] != bank) or ((data["timeline"]) and (timeline is None)):
			return None
		return colour

	plugins.active().points.subscribe("banques", BANK_COLOUR, answer)


# ─── Les tableaux ──────────────────────────────────────────


@pytest.fixture
def on_air(qtbot: QtBot, tmp_path: Path) -> DefaultScreen:
	ports = OnAirPorts(InMemoryOnAir(), InMemoryCuts(), InMemoryInsertions(), lambda _point, _data: [])
	opened = DefaultScreen(
		ports, tmp_path / "absente.sock", FixedClock(a("19:00")), sound_ports=in_memory_sound_ports()
	)
	qtbot.addWidget(opened)
	return opened


def _plays(banks: list[str]) -> list[DisplayedPlay]:
	"""Un passage de chaque banque ; l'événement du premier a le nom de la banque."""
	return [
		DisplayedPlay(
			a("18:00"), a("18:00") + SECOND, SECOND, None, "Neige", banks[0], None, bank, without_incident=True
		)
		for bank in banks
	]


def _on_air_table(on_air: DefaultScreen, _tmp_path: Path, banks: list[str]) -> QTableView:
	for play in _plays(banks):
		on_air._add_row([play.event] * 7 + [play.bank, "", ""], {}, (None, False), "passé")  # type: ignore[list-item]
	return on_air.ui.sounds_table


def _airplay_table(on_air: DefaultScreen, _tmp_path: Path, banks: list[str]) -> QTableView:
	view = QTableView(on_air)
	model = PlaysTable([title for _key, title in DefaultScreen.AIRPLAY_COLUMNS], view)
	model.show(_plays(banks), Sieve(), dated=False)
	view.setModel(model)
	view.setItemDelegate(EventStripe(view))
	return view


def _simulation_table(on_air: DefaultScreen, tmp_path: Path, banks: list[str]) -> QTableView:
	shown = SimulationScreen(
		FixedClock(datetime(2026, 11, 23).astimezone()),
		None,
		InMemorySimulatedEvents(),
		InMemorySearch(lists.WORDS),
		on_air,
	)
	lines = ["start;end;duration;artist;title;location;event;sequence;bank;without_incident;public_text"]
	lines += [
		f"2026-11-23 18:00:00;2026-11-23 18:01:00;00:01:00;;Titre;/t.flac;{banks[0]};;{bank};yes;" for bank in banks
	]
	path = tmp_path / "simulation.csv"
	path.write_text("\n".join(lines), encoding="utf-8-sig")
	shown._read(path)
	return shown.table


def _incidents_table(on_air: DefaultScreen, _tmp_path: Path, banks: list[str]) -> QTableView:
	repository = InMemoryIncidents()
	for rank, bank in enumerate(banks):
		event = Cited(rank, banks[0])
		repository.log.append(
			LogEntry(rank, a("18:00"), "incident", "dead air", "", bank=Cited(rank, bank), event=event)
		)
	screen = IncidentScreen(repository, parent=on_air)
	screen.refresh()
	return screen.ui.table


def _found_table(on_air: DefaultScreen, layout: Layout, found: list[Found]) -> QTableView:
	view = QTableView(on_air)
	model = FoundTable(InMemorySearch(lists.WORDS), layout, view)
	model.rows = [layout.row(one) for one in found]
	view.setModel(model)
	view.setItemDelegate(row_hover.RowHover(view))
	return view


def _banks_list(on_air: DefaultScreen, _tmp_path: Path, banks: list[str]) -> QTableView:
	found: list[Found] = [FoundBank("bank", rank, bank, mode="random") for rank, bank in enumerate(banks)]
	return _found_table(on_air, lists.BANKS.layout, found)


def _search(on_air: DefaultScreen, _tmp_path: Path, banks: list[str]) -> QTableView:
	return _found_table(on_air, search.LAYOUT, [Found("bank", rank, bank) for rank, bank in enumerate(banks)])


def _sounds(on_air: DefaultScreen, _tmp_path: Path, banks: list[str]) -> QTableView:
	found: list[Found] = [
		FoundSound("sound", rank, "Neige", state="active", banks=bank, sound_type="file", plays=0)
		for rank, bank in enumerate(banks)
	]
	return _found_table(on_air, lists.SOUNDS.layout, found)


TABLES: dict[str, Callable[[DefaultScreen, Path, list[str]], QTableView]] = {
	"l'onglet Antenne": _on_air_table,
	"l'onglet Airplay": _airplay_table,
	"l'onglet Simulation": _simulation_table,
	"l'onglet des incidents": _incidents_table,
	"la liste des banques": _banks_list,
	"la recherche": _search,
	"la colonne « Banques » des sonores": _sounds,
}


@when(
	parsers.re(r"(?P<table>.+) montre les banques « (?P<first>[^»]+) » et « (?P<second>[^»]+) »$"),
	target_fixture="view",
)
def shows(on_air: DefaultScreen, tmp_path: Path, table: str, first: str, second: str) -> QTableView:
	return TABLES[table](on_air, tmp_path, [first, second])


@when(parsers.parse("la recherche trouve l'événement « {name} »"), target_fixture="view")
def finds_event(on_air: DefaultScreen, name: str) -> QTableView:
	return _found_table(on_air, search.LAYOUT, [Found("event", 1, name)])


def _colours(view: QTableView, index: QModelIndex) -> tuple[str | None, str, str | None]:
	"""Le fond et le texte que le délégué donne à cette cellule, et la couleur qu'un export en garde."""
	delegate = view.itemDelegate()
	assert isinstance(delegate, row_hover.ColouredCells)
	option = QStyleOptionViewItem()
	option.palette = QPalette(QColor("#eeeeee"))
	delegate.initStyleOption(option, index)
	background = None
	if option.backgroundBrush != QBrush():
		background = option.backgroundBrush.color().name()
	return background, option.palette.color(QPalette.ColorRole.Text).name(), delegate.colour(index)


def _cells(view: QTableView) -> list[QModelIndex]:
	model = view.model()
	return [
		model.index(number // model.columnCount(), number % model.columnCount())
		for number in range(model.rowCount() * model.columnCount())
	]


def _coloured(view: QTableView) -> dict[str, tuple[str | None, str, str | None]]:
	"""Les cellules qu'un export garde en couleur, par leur texte."""
	found = [index for index in _cells(view) if _colours(view, index)[2] is not None]
	return {index.data(): _colours(view, index) for index in found}


@then(parsers.parse("la cellule « {bank} » est peinte en « {colour} », son texte en « {text} »"))
def painted(view: QTableView, bank: str, colour: str, text: str) -> None:
	assert _coloured(view)[bank] == (colour, text, colour)


@then(parsers.parse("la cellule « {bank} » garde les couleurs du tableau"))
def unpainted(view: QTableView, bank: str) -> None:
	assert bank in [index.data() for index in _cells(view)]
	assert bank not in _coloured(view)


@then("aucune autre cellule du tableau n'est colorée")
def only_one(view: QTableView) -> None:
	assert len([index for index in _cells(view) if _colours(view, index)[2] is not None]) == 1


# ─── La frise ──────────────────────────────────────────────


@when(parsers.re(r"l'antenne joue un sonore (?:de la banque « (?P<bank>[^»]+) »|sans banque)$"))
def plays(on_air: DefaultScreen, bank: str | None) -> None:
	start = a("19:00")
	sound = DisplayedSound(
		5,
		False,
		None,
		"Pluie",
		None,
		"/srv/pluie.flac",
		start,
		60.0,
		start + SECOND,
		0.0,
		None,
		position=0.0,
		bank=bank,
	)
	on_air.show_state(PlaybackState("playing", ongoing=sound))


@then(parsers.re(r"la frise du sonore en cours est au ton « ?(?P<colour>[^»]*?) ?»$"))
def tone(on_air: DefaultScreen, colour: str) -> None:
	assert on_air.ongoing_timeline.tone == ((colour) or (None))


@given("un plugin qui teinte la forme d'onde en vert")
def tinting_plugin() -> None:
	tint = WaveTint(((0.0, 20000.0),), lambda _levels, _base: QColor("#00ff00"))
	plugins.active().points.subscribe("teinte", POINT, lambda _data: tint)


@then(parsers.parse("au ton « {colour} », la forme d'onde est {name}"))
def drawn(trial: Trial, colour: str, name: str) -> None:
	assert isinstance(trial.shape, WaveShape)
	timeline = timeline_of(trial, 200, 1.0)
	timeline.show_tone(colour)
	assert dominant(drawn_image(timeline).pixelColor(100, HEIGHT // 2)) == name
