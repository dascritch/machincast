"""Scénarios du calendrier (https://github.com/dascritch/machincast/issues/662), et de ses règles
(https://github.com/dascritch/machincast/issues/911).

Ceux des règles (calendar_rules.feature) se jouent sur une grille en mémoire, sans PostgreSQL ; pour les autres, les
événements sont en base de test, et la fenêtre ouvre le dépôt au rôle machincast_interface. Les plugins « alternation » et
« rerun » s'abonnent au point « grid.substitutions » des plugins du binaire, que tests/conftest.py remet à vide après
chaque scénario. La fenêtre du plugin est ouverte seule, à une heure fixe ; les fichiers s'écrivent dans le répertoire du
scénario.
"""

import re
from collections.abc import Iterator
from dataclasses import dataclass, field, replace
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import Any

import machincast_calendar
import psycopg
import pytest
from calendar_doubles import Base, InMemoryPlanning, Scene
from machincast_alternation import rotation
from machincast_calendar import planning, rendering
from machincast_calendar.planning_postgres import PostgresPlanning
from machincast_calendar.planning_repository import PlanningRepository
from machincast_calendar.window import CalendarWindow
from machincast_rerun import replay
from PySide6.QtCore import QDate
from PySide6.QtWidgets import QCheckBox, QComboBox, QFileDialog
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot
from tests.database_fixtures import configuration_test
from tests.interface_steps import NAME, date_or_none

from conftest import PLUGIN
from machincast import created_files, plugins
from machincast.clock import FixedClock
from machincast.configuration import Configuration
from machincast.interface.table_formats import TableFormats
from machincast.plugins.manifest import read
from machincast.plugins.points import Points
from machincast.plugins.repository import Opener, Unreachable
from machincast.plugins.tables import POINT, Table, TableFormat
from machincast.shared import grid
from machincast.shared.colours import EVENT_COLOUR
from machincast.shared.metadata import EVENT_METADATA

scenarios(
	str(PLUGIN / "tests" / "features" / "calendar.feature"),
	str(PLUGIN / "tests" / "features" / "calendar_rules.feature"),
)

Connection = psycopg.Connection[tuple[object, ...]]
FOREIGN = "un tableau à garder\n"
DAYS = ("lundi", "mardi", "mercredi")


@dataclass
class Context:
	window: CalendarWindow | None = None
	directory: Path | None = None
	memory: InMemoryPlanning = field(default_factory=InMemoryPlanning)
	base: Base | None = None
	"""La base de test, pour les scénarios dans MachinCast ; sans elle, le scénario se joue en mémoire."""
	opened: Opener[PlanningRepository] | None = None
	"""De quoi ouvrir le dépôt, s'il n'est pas celui du scénario."""
	points: Points = field(default_factory=Points)
	filters: list[str] = field(default_factory=list)
	"""Les formats que le sélecteur de fichier a proposés."""
	"""Les points où le plugin s'abonne."""

	@property
	def scene(self) -> Scene:
		return (self.base) or (self.memory)


@pytest.fixture
def context(tmp_path: Path) -> Iterator[Context]:
	yield Context(directory=tmp_path)


def _configuration() -> Configuration:
	"""Celle des tests, sur la base de test à la place de celle de production, qui garde trente jours."""
	configuration = configuration_test()
	database = replace(configuration.database, production=configuration.database.test, retention=30)
	return replace(configuration, database=database)


def _plugin(context: Context, executable: str) -> plugins.Plugin:
	"""Le plugin, tel que ce binaire le charge."""
	binary = plugins.Context("0.9", executable, _configuration(), {}, {}, plugins.Live())
	return plugins.Plugin(read(PLUGIN), PLUGIN, binary, context.points)


def _names(text: str) -> list[str]:
	return re.findall(r"« ([^»]+) »", text)


def _window(context: Context) -> CalendarWindow:
	assert context.window is not None
	return context.window


def _path(context: Context, name: str) -> Path:
	assert context.directory is not None
	return context.directory / name


# ─── Étant donné ───────────────────────────────────────────


@given("la base de test")
def database(empty_database: Connection, context: Context) -> None:
	context.base = Base(empty_database)
	context.opened = _plugin(context, "Machin_interface").repository(PostgresPlanning)


@given("une base injoignable")
def unreachable(context: Context) -> None:
	context.memory.reachable = False


@given("une base qui ne garde pas les réglages")
def refusing(context: Context, monkeypatch: pytest.MonkeyPatch) -> None:
	def refuse(_kept: object) -> None:
		raise Unreachable("droit refusé")

	monkeypatch.setattr(context.memory, "keep", refuse)


@given("les événements :")
def events(context: Context, datatable: list[list[str]]) -> None:
	for name, public, priority, start, end, days in datatable[1:]:
		event = grid.Event(
			0,
			name.strip(),
			grid.Priority(priority.strip()),
			date_or_none(start.strip()),
			date_or_none(end.strip()),
			frozenset(grid.DAYS.index(day) for day in days.split()),
			grid.NEVER,
		)
		context.scene.add(event, (public.strip()) or (None))


@given("la semaine type du cœur :")
def typical_week(context: Context, datatable: list[list[str]]) -> None:
	for name, public, priority, day, start, end, rhythm in datatable[1:]:
		date_of_day = planning.typical_days()[DAYS.index(day)]
		event = grid.Event(1, name, grid.Priority(priority), None, None, frozenset(), grid.NEVER)
		starts, ends = date_or_none(f"{date_of_day} {start}"), date_or_none(f"{date_of_day} {end}")
		assert (starts is not None) and (ends is not None)
		context.memory.blocks.append(
			planning.TypicalBlock(event, grid.wall_hour(starts), grid.wall_hour(ends), (public) or (None), rhythm)
		)


@given(parsers.parse("« {name} » est supprimé le « {moment} »"))
def deleted(context: Context, name: str, moment: str) -> None:
	context.memory.delete(name, datetime.fromisoformat(moment).astimezone())


@given(parsers.re(r"l'alternance de « (?P<meta>[^»]+) » : (?P<ranks>«.+»)$"))
def alternation(context: Context, meta: str, ranks: str) -> None:
	candidates: list[int] = []
	rotation_ranks = {}
	for rank, name in enumerate(_names(ranks), start=1):
		identifier = context.scene.find(name)
		if identifier not in candidates:
			candidates.append(identifier)
		rotation_ranks[str(rank)] = identifier
	stored = {"mode": "monthly", "candidates": candidates, "rotation": rotation_ranks}
	context.scene.store(meta, {"alternation": stored})


@given(
	parsers.re(
		r"la rediffusion « (?P<name>[^»]+) » de « (?P<source>[^»]+) », J\+(?P<offset>\d+), le (?P<day>\w+) de"
		r" (?P<start>\d\d:\d\d) à (?P<end>\d\d:\d\d)$"
	)
)
def rerun_event(context: Context, name: str, source: str, offset: str, day: str, start: str, end: str) -> None:
	weekday = DAYS.index(day)
	first = date(2026, 11, 30) + timedelta(days=weekday)
	stored = {"source": context.scene.find(source), "offset": int(offset), "sounds": True}
	context.scene.add(
		grid.Event(
			0,
			name,
			grid.Priority.SHOW,
			date_or_none(f"{first} {start}"),
			date_or_none(f"{first} {end}"),
			frozenset({weekday}),
			grid.NEVER,
			properties={"rerun": stored},
		)
	)


@given(parsers.parse("la session du « {day} » de « {name} » est annulée"))
def cancelled(context: Context, day: str, name: str) -> None:
	context.scene.skip(name, date.fromisoformat(day))


@given("les plugins des émissions en alternance et des rediffusions, chargés")
def loaded() -> None:
	points = plugins.active().points
	points.subscribe("alternation", "grid.substitutions", lambda _data: rotation.substitution())
	points.subscribe("rerun", "grid.substitutions", lambda _data: replay.substitution())


@given(parsers.parse("un plugin qui colore « {name} » en « {colour} »"))
def colouring(context: Context, name: str, colour: str) -> None:
	"""Le plugin des couleurs des émissions, imité (https://github.com/dascritch/machincast/issues/628)."""
	coloured = context.scene.find(name)

	def answer(data: Any) -> str | None:
		if data.get("event") == coloured:
			return colour
		return None

	plugins.active().points.subscribe("couleurs", EVENT_COLOUR, answer)


@given(
	parsers.re(
		r"un plugin qui donne les métadonnées (?P<names>(?:« [^»]+ »(?:, )?)+), avec (?P<values>.+) pour « (?P<name>[^»]+) »$"
	)
)
def giving_metadata(context: Context, names: str, values: str, name: str) -> None:
	"""Le plugin des métadonnées, imité (https://github.com/dascritch/machincast/issues/649)."""
	given_to = context.scene.find(name)
	fields = {}
	for field_name in re.findall(r"« ([^»]+) »", names):
		fields[field_name] = ""
	by_name = dict(re.findall(r"« ([^»]+) » à « ([^»]+) »", values))

	def answer(data: Any) -> dict[str, str]:
		if data.get("event") is None:
			return fields
		if data.get("event") == given_to:
			return by_name
		return {}

	plugins.active().points.subscribe("metadata", EVENT_METADATA, answer)


@given(parsers.parse("la fenêtre du calendrier, ouverte le « {moment} »"))
@when(parsers.parse("la fenêtre du calendrier se rouvre, le « {moment} »"))
def opened(context: Context, qtbot: QtBot, moment: str) -> None:
	clock = FixedClock(datetime.fromisoformat(moment).astimezone())
	window = CalendarWindow(_configuration(), (context.opened) or (context.memory.opened), None, clock)
	qtbot.addWidget(window)
	context.window = window


@given("la liste des fichiers de MachinCast du scénario")
def listing(created_files_list: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setattr(created_files, "LIST", created_files_list)


@given(parsers.parse("le fichier « {name} », qui n'est pas de MachinCast"))
def foreign(context: Context, name: str) -> None:
	_path(context, name).write_text(FOREIGN, encoding="utf-8")


# ─── Quand ─────────────────────────────────────────────────


def _choose(box: QComboBox, text: str) -> None:
	index = box.findText(text)
	assert index >= 0, text
	box.setCurrentIndex(index)


def _qdate(text: str) -> QDate:
	day, month, year = text.split("/")
	return QDate(int(year), int(month), int(day))


@when(parsers.parse("je choisis le format « {format_label} », du « {first} » au « {last} »"))
def choose_format(context: Context, format_label: str, first: str, last: str) -> None:
	window = _window(context)
	_choose(window.format, format_label)
	window.first.setDate(_qdate(first))
	window.last.setDate(_qdate(last))


@when(parsers.parse("je choisis « {text} »"))
def choose(context: Context, text: str) -> None:
	window = _window(context)
	for box in (window.names, window.layout_choice):
		if box.findText(text) >= 0:
			_choose(box, text)
			return
	raise AssertionError(text)


@when(parsers.re(r"je (?P<gesture>coche|décoche) « (?P<label>.+) »$"))
def tick(context: Context, gesture: str, label: str) -> None:
	for box in _window(context).findChildren(QCheckBox):
		if box.text() == label:
			box.setChecked(gesture == "coche")
			return
	raise AssertionError(label)


@when(parsers.parse("j'exporte le planning dans « {name} »"))
def export(context: Context, name: str) -> None:
	_window(context).export_to(_path(context, name))


def _in_text(table: Table) -> bytes:
	lines = [table.name]
	for row in table.rows:
		texts = []
		for cell in row:
			text = str(cell.value)
			if cell.colour is not None:
				text += f" ({cell.colour})"
			texts.append(text)
		lines.append(" ".join(texts))
	return "\n".join([*lines, ""]).encode()


@given("un plugin de tableur, qui offre « Essai (*.essai) »")
def spreadsheet(context: Context) -> None:
	"""Celui des tableurs, imité (https://github.com/dascritch/machincast/issues/391)."""
	plugins.active().points.subscribe("essai", POINT, lambda _data: TableFormat("Essai", ".essai", _in_text))
	TableFormats(lambda point, data: plugins.active().points.collect(point, data), _window(context))


@when(parsers.parse("je clique sur « Exporter… », vers « {name} », au format « {filter_} »"))
def click_export(context: Context, monkeypatch: pytest.MonkeyPatch, name: str, filter_: str) -> None:
	def choose(_parent: object, _title: str, _suggested: str, filters: str) -> tuple[str, str]:
		context.filters = filters.split(";;")
		return str(_path(context, name)), filter_

	monkeypatch.setattr(QFileDialog, "getSaveFileName", choose)
	_window(context).export_button.click()


@then(parsers.parse("le sélecteur de fichier a proposé {filters}"))
def offered_formats(context: Context, filters: str) -> None:
	assert context.filters == NAME.findall(filters)


@when(parsers.parse("le plugin du calendrier s'enregistre dans « {executable} »"))
def register(context: Context, executable: str) -> None:
	machincast_calendar.register(_plugin(context, executable))


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.parse("les dates proposées vont du « {first} » au « {last} »"))
def proposed(context: Context, first: str, last: str) -> None:
	window = _window(context)
	assert (window.first.date(), window.last.date()) == (_qdate(first), _qdate(last))


@then(parsers.parse("les dates possibles vont du « {lowest} » au « {highest} »"))
def possible(context: Context, lowest: str, highest: str) -> None:
	window = _window(context)
	assert (window.first.minimumDate(), window.first.maximumDate()) == (_qdate(lowest), _qdate(highest))
	assert (window.last.minimumDate(), window.last.maximumDate()) == (_qdate(lowest), _qdate(highest))


@then(parsers.parse("le fichier « {name} » est :"))
def file_is(context: Context, name: str, docstring: str) -> None:
	assert _path(context, name).read_text(encoding="utf-8") == docstring + "\n"


@then(parsers.parse("le fichier « {name} » contient « {text} »"))
def contains(context: Context, name: str, text: str) -> None:
	content = _path(context, name).read_text(encoding="utf-8")
	assert text in content, content


@then(parsers.parse("le fichier « {name} » ne contient pas « {text} »"))
def lacks(context: Context, name: str, text: str) -> None:
	assert text not in _path(context, name).read_text(encoding="utf-8")


@then(parsers.parse("le fichier « {name} » n'existe pas"))
def absent(context: Context, name: str) -> None:
	assert not _path(context, name).exists()


@then(parsers.parse("le fichier « {name} » est un PDF"))
def is_pdf(context: Context, name: str) -> None:
	content = _path(context, name).read_bytes()
	assert content.startswith(b"%PDF-"), content[:20]
	assert len(content) > 1000


@then(parsers.parse("« {name} » est dans la liste des fichiers de MachinCast"))
def listed(context: Context, name: str) -> None:
	assert created_files.listed(_path(context, name))


@then(parsers.parse("le fichier « {name} » n'a pas changé"))
def unchanged(context: Context, name: str) -> None:
	assert _path(context, name).read_text(encoding="utf-8") == FOREIGN


@then(parsers.parse("la fenêtre dit « {text} »"))
def says(context: Context, text: str) -> None:
	assert text in _window(context).result.text(), _window(context).result.text()


@then("les dates ne se choisissent pas")
def no_dates(context: Context) -> None:
	window = _window(context)
	assert (not window.first.isEnabled()) and (not window.last.isEnabled())


@then("les dates se choisissent")
def dates(context: Context) -> None:
	window = _window(context)
	assert window.first.isEnabled() and window.last.isEnabled()


@then("la présentation ne se choisit pas")
def no_layout(context: Context) -> None:
	assert not _window(context).layout_choice.isEnabled()


@then(parsers.re(r"il s'abonne seulement à (?P<points>.+)"))
def subscribed(context: Context, points: str) -> None:
	found = [point for point in context.points.declared() if context.points.subscribers(point) != []]
	assert found == _names(points)


@then(
	parsers.re(
		r"elle propose « (?P<format_label>[^»]+) », « (?P<names>[^»]+) », « (?P<layout>[^»]+) »,"
		r" (?P<cancelled>les sessions annulées|sans les sessions annulées),"
		r" (?P<extras>sans les rediffusions ni les couleurs|avec les rediffusions et les couleurs)$"
	)
)
def proposes(context: Context, format_label: str, names: str, layout: str, cancelled: str, extras: str) -> None:
	window = _window(context)
	assert (window.format.currentText(), window.names.currentText(), window.layout_choice.currentText()) == (
		format_label,
		names,
		layout,
	)
	shown = extras == "avec les rediffusions et les couleurs"
	assert (window.cancelled.isChecked(), window.reruns.isChecked(), window.colours.isChecked()) == (
		cancelled == "les sessions annulées",
		shown,
		shown,
	)


@then(parsers.re(r"« (?P<label>[^»]+) » (?P<state>est cochée|n'est pas cochée)$"))
def ticked(context: Context, label: str, state: str) -> None:
	for box in _window(context).findChildren(QCheckBox):
		if box.text() == label:
			assert box.isChecked() == (state == "est cochée")
			return
	raise AssertionError(label)


@then(parsers.parse("« {label} » a pour infobulle « {tooltip} »"))
def box_tooltip(context: Context, label: str, tooltip: str) -> None:
	"""https://github.com/dascritch/machincast/issues/762"""
	for box in _window(context).findChildren(QCheckBox):
		if box.text() == label:
			assert box.toolTip() == tooltip
			return
	raise AssertionError(label)


# ─── Semaine type, la part du créneau que donne un plugin (https://github.com/dascritch/machincast/issues/856) ───


@when(
	parsers.parse("la semaine type est exportée avec « {slow} » à la moitié de son créneau, et « {weekly} » en entier"),
	target_fixture="exported_document",
)
def typical_exported(slow: str, weekly: str) -> str:
	days = planning.typical_days()
	blocks = []
	for rank, (name, share) in enumerate(((slow, 0.5), (weekly, None))):
		event = grid.Event(rank + 1, name, grid.Priority.SHOW, None, None, frozenset(), grid.NEVER)
		start = datetime.combine(days[rank], time(7))
		blocks.append(planning.TypicalBlock(event, start, start + timedelta(hours=2), None, share=share))
	sessions = planning.typical_sessions(blocks)
	options = planning.Options(first=days[0], last=days[-1], layout=planning.TYPICAL, format=planning.HTML)
	return rendering.typical_document(sessions, options)


@then(
	parsers.parse(
		"dans le document, « {slow} » occupe {slow_width} % de la largeur de sa colonne, et « {weekly} » {width} %"
	)
)
def widths_in_document(exported_document: str, slow: str, slow_width: str, weekly: str, width: str) -> None:
	found = {}
	for block in re.finditer(
		r'<svg class="bloc [^"]*" x="[\d.]+%" y="[^"]*" width="([\d.]+)%"[^>]*>.*?</svg>', exported_document, re.DOTALL
	):
		for name in (slow, weekly):
			if f'<span class="summary p-name">{name}</span>' in block.group(0):
				found[name] = block.group(1)
	assert found == {slow: slow_width, weekly: width}, found
