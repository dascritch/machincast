"""Scénarios du calendrier (https://github.com/dascritch/machincast/issues/662).

Les événements sont en base de test ; les plugins « alternation » et « rerun » s'abonnent au point
« grid.substitutions » des plugins du binaire, que tests/conftest.py remet à vide après chaque scénario. La fenêtre
du plugin est ouverte seule, à une heure fixe, au rôle machincast_interface ; les fichiers s'écrivent dans le
répertoire du scénario.
"""

import dataclasses
import json
import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

import machincast_calendar
import psycopg
import pytest
from machincast_alternation import rotation
from machincast_calendar import planning, rendering
from machincast_calendar.window import CalendarWindow
from machincast_rerun import replay
from PySide6.QtCore import QDate
from PySide6.QtWidgets import QCheckBox, QComboBox
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot
from tests.database_fixtures import configuration_test, sample_database_parameters
from tests.interface_steps import date_or_none

from conftest import PLUGIN
from machincast import created_files, plugins
from machincast.clock import FixedClock
from machincast.database import Role, open_connection
from machincast.shared.colours import EVENT_COLOUR
from machincast.shared.metadata import EVENT_METADATA

scenarios(str(PLUGIN / "tests" / "features" / "calendar.feature"))

Connection = psycopg.Connection[tuple[object, ...]]
FOREIGN = "un tableau à garder\n"
DAYS = {"lundi": "monday", "mardi": "tuesday", "mercredi": "wednesday"}


@dataclass
class Context:
	window: CalendarWindow | None = None
	directory: Path | None = None
	points: list[str] = field(default_factory=list)
	"""Les points auxquels le plugin s'abonne."""


@pytest.fixture
def context(tmp_path: Path) -> Iterator[Context]:
	yield Context(directory=tmp_path)


def _identifier(connection: Connection, name: str) -> int:
	found = connection.execute("SELECT id FROM events WHERE internal_name = %s", (name,)).fetchone()
	assert found is not None, name
	return int(str(found[0]))


def _names(text: str) -> list[str]:
	return re.findall(r"« ([^»]+) »", text)


def _window(context: Context) -> CalendarWindow:
	assert context.window is not None
	return context.window


def _path(context: Context, name: str) -> Path:
	assert context.directory is not None
	return context.directory / name


# ─── Étant donné ───────────────────────────────────────────


@given("les événements :")
def events(empty_database: Connection, datatable: list[list[str]]) -> None:
	for name, public, priority, start, end, days in datatable[1:]:
		day_list = []
		if days.strip():
			day_list.append(days.strip())
		empty_database.execute(
			"INSERT INTO events (internal_name, public_name, priority, starts_at, ends_at, recurrence_days)"
			" VALUES (%s, %s, %s, %s, %s, %s::weekday[])",
			(
				name.strip(),
				(public.strip()) or (None),
				priority.strip(),
				date_or_none(start.strip()),
				date_or_none(end.strip()),
				day_list,
			),
		)


def _properties(connection: Connection, name: str, value: dict[str, Any]) -> None:
	connection.execute(
		"UPDATE events SET properties = properties || %s::jsonb WHERE internal_name = %s", (json.dumps(value), name)
	)


@given(parsers.re(r"l'alternance de « (?P<meta>[^»]+) » : (?P<ranks>«.+»)$"))
def alternation(empty_database: Connection, meta: str, ranks: str) -> None:
	candidates: list[int] = []
	rotation_ranks = {}
	for rank, name in enumerate(_names(ranks), start=1):
		identifier = _identifier(empty_database, name)
		if identifier not in candidates:
			candidates.append(identifier)
		rotation_ranks[str(rank)] = identifier
	_properties(
		empty_database, meta, {"alternation": {"mode": "monthly", "candidates": candidates, "rotation": rotation_ranks}}
	)


@given(
	parsers.re(
		r"la rediffusion « (?P<name>[^»]+) » de « (?P<source>[^»]+) », J\+(?P<offset>\d+), le (?P<day>\w+) de"
		r" (?P<start>\d\d:\d\d) à (?P<end>\d\d:\d\d)$"
	)
)
def rerun_event(
	empty_database: Connection, name: str, source: str, offset: str, day: str, start: str, end: str
) -> None:
	weekday = list(DAYS.values()).index(DAYS[day])
	first = date(2026, 11, 30) + timedelta(days=weekday)
	stored = {"source": _identifier(empty_database, source), "offset": int(offset), "sounds": True}
	empty_database.execute(
		"INSERT INTO events (internal_name, priority, starts_at, ends_at, recurrence_days, properties)"
		" VALUES (%s, 'show', %s, %s, %s::weekday[], %s::jsonb)",
		(
			name,
			date_or_none(f"{first} {start}"),
			date_or_none(f"{first} {end}"),
			[DAYS[day]],
			json.dumps({"rerun": stored}),
		),
	)


@given(parsers.parse("la session du « {day} » de « {name} » est annulée"))
def cancelled(empty_database: Connection, day: str, name: str) -> None:
	empty_database.execute(
		"INSERT INTO event_skips (event_id, day) VALUES (%s, %s)", (_identifier(empty_database, name), day)
	)


@given("les plugins des émissions en alternance et des rediffusions, chargés")
def loaded() -> None:
	points = plugins.active().points
	points.subscribe("alternation", "grid.substitutions", lambda _data: rotation.substitution())
	points.subscribe("rerun", "grid.substitutions", lambda _data: replay.substitution())


@given(parsers.parse("un plugin qui colore « {name} » en « {colour} »"))
def colouring(empty_database: Connection, name: str, colour: str) -> None:
	"""Le plugin des couleurs des émissions, imité (https://github.com/dascritch/machincast/issues/628)."""
	coloured = _identifier(empty_database, name)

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
def giving_metadata(empty_database: Connection, names: str, values: str, name: str) -> None:
	"""Le plugin des métadonnées, imité (https://github.com/dascritch/machincast/issues/649)."""
	given_to = _identifier(empty_database, name)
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
	configuration = configuration_test()
	configuration = dataclasses.replace(
		configuration, database=dataclasses.replace(configuration.database, retention=30)
	)

	def connect() -> psycopg.Connection[Any]:
		return open_connection(*sample_database_parameters(), Role.INTERFACE)

	window = CalendarWindow(configuration, connect, None, FixedClock(datetime.fromisoformat(moment).astimezone()))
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


@dataclass
class _PluginContext:
	executable: str
	configuration: Any = None


@dataclass
class _Plugin:
	context: _PluginContext
	registered: list[str]

	def on(self, point: str, _function: Any) -> None:
		self.registered.append(point)


@when(parsers.parse("le plugin du calendrier s'enregistre dans « {executable} »"))
def register(context: Context, executable: str) -> None:
	machincast_calendar.register(_Plugin(_PluginContext(executable), context.points))  # type: ignore[arg-type]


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
	assert context.points == _names(points)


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


# ─── Semaine type, une émission toutes les 4 semaines (https://github.com/dascritch/machincast/issues/856) ───


@when(
	parsers.parse(
		"la semaine type est exportée avec « {slow} » une fois toutes les 4 semaines, et « {weekly} » chaque semaine"
	),
	target_fixture="exported_document",
)
def typical_exported(slow: str, weekly: str) -> str:
	days = planning.typical_days()
	sessions = []
	for rank, (name, every_weeks) in enumerate(((slow, 4), (weekly, None))):
		day = days[rank]
		sessions.append(
			planning.Session(
				event=rank + 1,
				start=datetime(day.year, day.month, day.day, 7).astimezone(),
				end=datetime(day.year, day.month, day.day, 9).astimezone(),
				internal_name=name,
				public_name=None,
				priority="show",
				every_weeks=every_weeks,
			)
		)
	options = planning.Options(first=days[0], last=days[-1], layout=planning.TYPICAL, format=planning.HTML)
	return rendering.typical_document(sessions, options)


@then(
	parsers.parse(
		"dans le document, « {slow} » occupe {slow_width} % de la largeur de la grille, et « {weekly} » {width} %"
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
