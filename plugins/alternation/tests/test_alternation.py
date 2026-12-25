"""Scénarios des émissions en alternance (https://github.com/dascritch/machincast/issues/609).

Les événements sont en base de test ; le plugin s'abonne au point « grid.substitutions » des plugins du binaire
(machincast.plugins.active), que tests/conftest.py remet à vide après chaque scénario. La section de la fiche est
ouverte seule, au rôle machincast_interface, à une heure fixe.
"""

import html
import json
import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any

import machincast_alternation
import psycopg
import pytest
from machincast_alternation import cleanup, rotation, sharing
from machincast_alternation.section import AlternationSection
from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QComboBox, QLabel
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot
from tests.database_fixtures import sample_database_parameters
from tests.english import english
from tests.event_lines import event_lines
from tests.interface_steps import Context as InterfaceContext
from tests.interface_steps import date_or_none, opened_card
from tests.modals import click_modal

from conftest import PLUGIN
from machincast import plugins
from machincast.clock import FixedClock, SystemClock
from machincast.database import Role, open_connection
from machincast.interface import grid_check, next_broadcast
from machincast.interface.calendar import Block, typical_blocks
from machincast.interface.card import Refusal
from machincast.interface.event_card import EventCard
from machincast.shared import grid
from machincast.shared.grid_postgres import current_grid

scenarios(str(PLUGIN / "tests" / "features" / "alternation.feature"))

Connection = psycopg.Connection[tuple[object, ...]]
EMPTY = "—"


@dataclass
class Context:
	read: list[grid.Event] = field(default_factory=list)
	section: AlternationSection | None = None
	connection: Connection | None = None
	changes: list[None] = field(default_factory=list)
	replaced: list[bool] = field(default_factory=list)
	grid_replaced: list[bool] = field(default_factory=list)
	announced: list[str] = field(default_factory=list)
	"""Ce que la section a annoncé de la grille changée (https://github.com/dascritch/machincast/issues/661)."""
	lines: dict[str, dict[str, str]] = field(default_factory=dict)
	slot: str = ""
	"""Ce que dit un créneau partagé (https://github.com/dascritch/machincast/issues/762)."""
	blocks: list[Block] = field(default_factory=list)
	"""Les blocs de la semaine type (https://github.com/dascritch/machincast/issues/757)."""


@pytest.fixture
def context(qtbot: QtBot) -> Iterator[Context]:
	found = Context()
	yield found
	if found.connection is not None:
		found.connection.close()


def _identifier(connection: Connection, name: str) -> int:
	found = connection.execute("SELECT id FROM events WHERE internal_name = %s", (name,)).fetchone()
	assert found is not None, name
	return int(str(found[0]))


def _names(text: str) -> list[str]:
	return re.findall(r"« ([^»]+) »", text)


@given("les événements :")
def events(empty_database: Connection, datatable: list[list[str]]) -> None:
	for name, priority, start, end, days in datatable[1:]:
		day_list = []
		if days.strip():
			day_list.append(days.strip())
		empty_database.execute(
			"INSERT INTO events (internal_name, priority, starts_at, ends_at, recurrence_days)"
			" VALUES (%s, %s, %s, %s, %s::weekday[])",
			(name.strip(), priority.strip(), date_or_none(start.strip()), date_or_none(end.strip()), day_list),
		)


@given("le plugin des émissions en alternance, chargé")
def loaded() -> None:
	plugins.active().points.subscribe("alternation", "grid.substitutions", lambda _data: rotation.substitution())


def _update(connection: Connection, name: str, path: list[str], value: object) -> None:
	connection.execute(
		"UPDATE events SET properties = jsonb_set(properties, %s, %s::jsonb, true) WHERE internal_name = %s",
		(path, json.dumps(value), name),
	)


@given(parsers.re(r"l'alternance de « (?P<meta>[^»]+) » : (?P<ranks>(?:«|—).+)"))
def alternation(empty_database: Connection, meta: str, ranks: str) -> None:
	ranked: dict[str, int | None] = {}
	candidates: list[int] = []
	for rank, cell in enumerate(ranks.split(", "), start=1):
		chosen = None
		if cell.strip() != EMPTY:
			chosen = _identifier(empty_database, _names(cell)[0])
			if chosen not in candidates:
				candidates.append(chosen)
		ranked[str(rank)] = chosen
	_update(
		empty_database,
		meta,
		["alternation"],
		{"candidates": sorted(candidates), "rotation": ranked, "choices": {}},
	)


@given(parsers.re(r"l'alternance par quinzaine de « (?P<meta>[^»]+) » : « (?P<first>[^»]+) », « (?P<second>[^»]+) »"))
def fortnightly(empty_database: Connection, meta: str, first: str, second: str) -> None:
	ranked = {"1": _identifier(empty_database, first), "2": _identifier(empty_database, second)}
	_update(
		empty_database,
		meta,
		["alternation"],
		{"mode": "fortnightly", "candidates": sorted(ranked.values()), "rotation": ranked, "choices": {}},
	)


@given(parsers.parse("le passage du « {day} » de « {meta} » choisi : « {name} »"))
def choice(empty_database: Connection, day: str, meta: str, name: str) -> None:
	_update(empty_database, meta, ["alternation", "choices", day], _identifier(empty_database, name))


@given(parsers.parse("la propriété « {key} » de « {meta} » : « {value} »"))
def other_property(empty_database: Connection, key: str, meta: str, value: str) -> None:
	_update(empty_database, meta, [key], value)


@when("la grille est lue")
def read(empty_database: Connection, context: Context) -> None:
	context.read = current_grid(empty_database).grid()


@when("la grille du calendrier est lue, événements supprimés compris")
def read_with_deleted(empty_database: Connection, context: Context) -> None:
	"""https://github.com/dascritch/machincast/issues/705"""
	context.read = current_grid(empty_database).grid_with_deleted()


@given(parsers.parse("l'événement « {name} », le jeudi de {start} à {end}, depuis le {day}"))
def thursday(empty_database: Connection, name: str, start: str, end: str, day: str) -> None:
	empty_database.execute(
		"INSERT INTO events (internal_name, priority, starts_at, ends_at, recurrence_days)"
		" VALUES (%s, 'show', %s, %s, '{thursday}')",
		(name, date_or_none(f"{day} {start}"), date_or_none(f"{day} {end}")),
	)


@given(parsers.parse("« {name} » supprimé le « {moment} »"))
def deleted(empty_database: Connection, name: str, moment: str) -> None:
	empty_database.execute("UPDATE events SET deleted_at = %s WHERE internal_name = %s", (date_or_none(moment), name))


@when(parsers.parse("la prochaine diffusion des événements est lue, le « {moment} »"), target_fixture="broadcasts")
def next_read(empty_database: Connection, moment: str) -> dict[int, next_broadcast.Broadcast]:
	"""https://github.com/dascritch/machincast/issues/670"""
	with empty_database.transaction():
		return next_broadcast.next_broadcasts(current_grid(empty_database), datetime.fromisoformat(moment))


@then("la prochaine diffusion est :")
def next_shown(
	empty_database: Connection, broadcasts: dict[int, next_broadcast.Broadcast], datatable: list[list[str]]
) -> None:
	found = []
	for name, _expected in datatable[1:]:
		shown = "aucune"
		broadcast = broadcasts.get(_identifier(empty_database, name))
		if broadcast is not None:
			shown = f"{broadcast.start:%Y-%m-%d %H:%M}"
		found.append([name, shown])
	assert found == datatable[1:]


MONTHS = {
	"décembre 2026": (datetime(2026, 12, 1), datetime(2027, 1, 1)),
	"janvier 2027": (datetime(2027, 1, 1), datetime(2027, 2, 1)),
}


@then(parsers.re(r"le calendrier de (?P<month>décembre 2026|janvier 2027) montre (?P<shown>.+)"))
def month(context: Context, month: str, shown: str) -> None:
	found = []
	first, last = MONTHS[month]
	for planned in grid.plan(context.read, first, last):
		if (planned.start.weekday() == 2) and (planned.start.hour == 20) and (not planned.skipped):
			found.append((planned.occurrence.event.name, planned.start.day))
	expected = []
	for name, day in re.findall(r"« ([^»]+) » le (\d+)", shown):
		expected.append((name, int(day)))
	assert found == expected


@then(parsers.re(r"la grille lue a (?P<names>«.+»)"))
def read_names(context: Context, names: str) -> None:
	found = []
	for event in context.read:
		found.append(event.name)
	assert found == _names(names)


@then(parsers.parse("depuis le « {first} », le « {day} » est la {rank:d} semaine de sa quinzaine"))
def fortnight(first: str, day: str, rank: int) -> None:
	assert rotation.fortnight(date.fromisoformat(day), date.fromisoformat(first)) == rank


@then(parsers.parse("le « {day} » est le {rank:d} de son mois"))
def week(day: str, rank: int) -> None:
	assert rotation.week(date.fromisoformat(day)) == rank


# ─── La section de la fiche ────────────────────────────────


def _open(context: Context, qtbot: QtBot, identifier: int | None, moment: str) -> None:
	socket, database = sample_database_parameters()
	context.connection = open_connection(socket, database, Role.INTERFACE)
	clock = FixedClock(datetime.fromisoformat(moment).astimezone())
	section = AlternationSection(context.connection, clock)
	qtbot.addWidget(section)
	section.changed.connect(lambda: context.changes.append(None))
	section.replaces_items.connect(context.replaced.append)
	section.replaces_grid.connect(context.grid_replaced.append)
	section.modified_grid.connect(context.announced.append)
	with context.connection.transaction():
		section.read(identifier)
	section.show()
	context.section = section
	context.changes.clear()


@when(parsers.parse("j'ouvre la section des émissions en alternance de « {meta} », le « {moment} »"))
def open_section(empty_database: Connection, context: Context, qtbot: QtBot, meta: str, moment: str) -> None:
	_open(context, qtbot, _identifier(empty_database, meta), moment)


@when(parsers.parse("j'ouvre la section des émissions en alternance d'un nouvel événement, le « {moment} »"))
def open_new(empty_database: Connection, context: Context, qtbot: QtBot, moment: str) -> None:
	_open(context, qtbot, None, moment)


def _section(context: Context) -> AlternationSection:
	assert context.section is not None
	return context.section


@then("la récurrence est « Créneau en alternance », et la section remplace la liste de lecture")
def ticked(context: Context) -> None:
	assert _section(context).recurrence.currentText() == "Créneau en alternance"
	assert context.replaced[-1] is True
	assert not _section(context).content.isHidden()


@then(parsers.re(r"la récurrence est « (?P<text>[^»]+) »$"))
def recurrence_is(context: Context, text: str) -> None:
	assert _section(context).recurrence.currentText() == text
	assert _section(context).content.isHidden()


@then("la section remplace la liste de lecture")
def replaces(context: Context) -> None:
	assert context.replaced[-1] is True


@then("la section ne remplace plus la liste de lecture")
def gives_back(context: Context) -> None:
	assert context.replaced[-1] is False
	assert _section(context).content.isHidden()


@then(
	parsers.re(r"elle propose les émissions (?P<offered>.+), dont (?:(?P<chosen>«.+) sont cochées|aucune n'est cochée)")
)
def offered(context: Context, offered: str, chosen: str | None) -> None:
	candidates = _section(context).candidates
	found = []
	ticked_list = []
	for index in range(candidates.count()):
		item = candidates.item(index)
		assert item is not None
		found.append(item.text())
		if item.checkState() == Qt.CheckState.Checked:
			ticked_list.append(item.text())
	assert (found, ticked_list) == (_names(offered), _names((chosen) or ("")))


def _caption(section: AlternationSection, box: QComboBox, form: Any) -> str:
	label = form.labelForField(box)
	assert isinstance(label, QLabel)
	return label.text()


@then(parsers.re(r"son rythme est « (?P<mode>[^»]+) »(?:, parmi (?P<modes>.+))?"))
def mode(context: Context, mode: str, modes: str | None) -> None:
	box = _section(context).mode
	assert box.currentText() == mode
	if modes is not None:
		found = []
		for index in range(box.count()):
			found.append(box.itemText(index))
		assert found == _names(modes)


@when(parsers.parse("je choisis le rythme « {mode} »"))
def choose_mode(context: Context, mode: str) -> None:
	box = _section(context).mode
	box.setCurrentIndex(box.findText(mode))


@then(parsers.parse("la rotation montre {count:d} semaines"))
def shown_ranks(context: Context, count: int) -> None:
	assert len(_section(context).rank_boxes()) == count
	hidden = 0
	for box in _section(context).rotation_boxes:
		if box.isHidden():
			hidden += 1
	assert hidden == len(rotation.WEEKS) - count


@then(parsers.parse("le passage du « {day} » est « {text} »"))
def coming_text(context: Context, day: str, text: str) -> None:
	section = _section(context)
	assert section.coming_boxes[section.days.index(date.fromisoformat(day))].currentText() == text


@then("sa rotation est :")
def ranks(context: Context, datatable: list[list[str]]) -> None:
	section = _section(context)
	found = []
	for box in section.rank_boxes():
		found.append([_caption(section, box, section.rotation_form), box.currentText()])
	expected = []
	for rank, name in datatable[1:]:
		expected.append([rank.strip(), name.strip()])
	assert found == expected


@then(parsers.re(r"sa rotation est par (?P<captions>.+)"))
def rank_captions(context: Context, captions: str) -> None:
	section = _section(context)
	found = []
	for box in section.rotation_boxes:
		found.append(_caption(section, box, section.rotation_form))
	assert found == _names(captions)


@then(parsers.re(r"la rotation est (?P<names>.+)"))
def rotation_names(context: Context, names: str) -> None:
	found = []
	for box in _section(context).rank_boxes():
		found.append(box.currentText())
	assert found == _names(names)


@then(parsers.parse("ses {count:d} prochains passages commencent par :"))
def coming(context: Context, count: int, datatable: list[list[str]]) -> None:
	section = _section(context)
	assert len(section.coming_boxes) == count
	found = []
	for box in section.coming_boxes[: len(datatable) - 1]:
		found.append([_caption(section, box, section.coming_form), box.currentText()])
	expected = []
	for day, name in datatable[1:]:
		expected.append([day.strip(), name.strip()])
	assert found == expected


@then("la section ne signale aucun changement")
def no_change(context: Context) -> None:
	assert context.changes == []


@then("la section signale un changement")
def change(context: Context) -> None:
	assert context.changes != []


@then(parsers.parse("elle dit « {text} »"))
def says(context: Context, text: str) -> None:
	assert _section(context).coming_note.text() == text


@when(parsers.parse("je choisis « {name} » pour le passage du « {day} »"))
def choose(context: Context, name: str, day: str) -> None:
	section = _section(context)
	box = section.coming_boxes[section.days.index(date.fromisoformat(day))]
	box.setCurrentIndex(box.findText(name))


@when(parsers.parse("je décoche l'émission « {name} »"))
def untick_show(context: Context, name: str) -> None:
	(item,) = _section(context).candidates.findItems(name, Qt.MatchFlag.MatchExactly)
	item.setCheckState(Qt.CheckState.Unchecked)


def _choose(box: QComboBox, text: str) -> None:
	index = box.findText(text)
	assert index >= 0, (text, _texts(box))
	box.setCurrentIndex(index)


def _texts(box: QComboBox) -> list[str]:
	found = []
	for index in range(box.count()):
		found.append(box.itemText(index))
	return found


@when(parsers.parse("je choisis la récurrence « {text} »"))
def choose_recurrence(context: Context, text: str) -> None:
	_choose(_section(context).recurrence, text)


@when("la section s'enregistre")
def save(empty_database: Connection, context: Context) -> None:
	assert context.connection is not None
	with context.connection.transaction():
		_section(context).write(_identifier(empty_database, "Mercredi soir"))


@then(parsers.parse("la section refuse l'enregistrement : « {message} »"))
def refused(empty_database: Connection, context: Context, message: str) -> None:
	assert context.connection is not None
	with pytest.raises(Refusal) as refusal, context.connection.transaction():
		_section(context).write(_identifier(empty_database, "Mercredi soir"))
	assert str(refusal.value) == message


@then(parsers.parse("« {name} » a pour propriétés :"))
def stored(empty_database: Connection, name: str, docstring: str) -> None:
	found = empty_database.execute("SELECT properties FROM events WHERE internal_name = %s", (name,)).fetchone()
	assert found is not None
	assert found[0] == json.loads(docstring)


# ─── Le plugin ─────────────────────────────────────────────


@dataclass
class Registered:
	points: list[str] = field(default_factory=list)


@dataclass
class _Context:
	executable: str
	configuration: Any = None


@dataclass
class _Plugin:
	context: _Context
	registered: Registered

	def on(self, point: str, function: Any) -> None:
		self.registered.points.append(point)


@pytest.fixture
def registered() -> Registered:
	return Registered()


@when(parsers.parse("le plugin des émissions en alternance s'enregistre dans « {executable} »"))
def register(registered: Registered, executable: str) -> None:
	machincast_alternation.register(_Plugin(_Context(executable), registered))  # type: ignore[arg-type]


@then(parsers.re(r"il s'abonne seulement à (?P<points>.+)"))
def subscribed(registered: Registered, points: str) -> None:
	assert registered.points == _names(points)


# ─── Créer une émission sur le créneau partagé ─────────────


@then(parsers.parse("le bouton « {label} » est à côté de « {caption} »"))
def create_button(context: Context, label: str, caption: str) -> None:
	section = _section(context)
	assert section.creation.text() == label
	assert section.candidates_caption.text() == caption
	assert section.creation.parentWidget() is section.candidates_caption.parentWidget()
	assert abs(section.creation.y() - section.candidates_caption.y()) < section.creation.height()


@when(parsers.parse("je crée l'émission « {name} » sur ce créneau partagé"))
def create(context: Context, name: str) -> None:
	section = _section(context)
	section.ask_name = lambda _parent: name  # type: ignore[method-assign]
	section.creation.click()


@when(parsers.parse("j'abandonne la création d'une émission sur ce créneau partagé, par « {text} »"))
def abandon(context: Context, text: str) -> None:
	click_modal(text)
	_section(context).creation.click()


@then(parsers.re(r"elle dit, sous ses émissions, « (?P<text>.+) »$"))
def candidates_note(context: Context, text: str) -> None:
	assert _section(context).candidates_note.text() == text


@then(parsers.parse("l'événement « {name} » n'existe pas encore"))
def missing(empty_database: Connection, name: str) -> None:
	assert empty_database.execute("SELECT 1 FROM events WHERE internal_name = %s", (name,)).fetchone() is None


@when(parsers.parse("je choisis « {name} » pour le {rank:d}e rang de la rotation"))
def choose_rank(context: Context, name: str, rank: int) -> None:
	box = _section(context).rotation_boxes[rank - 1]
	box.setCurrentIndex(box.findText(name))


@then(parsers.parse("l'événement « {name} » est une émission, de « {start} » à « {end} », sans jour de récurrence"))
def created(empty_database: Connection, name: str, start: str, end: str) -> None:
	found = empty_database.execute(
		"SELECT priority::text, starts_at, ends_at, recurrence_days::text[] FROM events WHERE internal_name = %s",
		(name,),
	).fetchone()
	assert found == ("show", date_or_none(start), date_or_none(end), [])


@then(parsers.parse("l'alternance de « {meta} » a « {name} » parmi ses émissions, et au {rank:d}e rang de sa rotation"))
def in_alternation(empty_database: Connection, meta: str, name: str, rank: int) -> None:
	found = empty_database.execute("SELECT properties FROM events WHERE internal_name = %s", (meta,)).fetchone()
	assert found is not None
	stored = found[0]["alternation"]  # type: ignore[index]
	identifier = _identifier(empty_database, name)
	assert identifier in stored["candidates"]
	assert stored["rotation"][str(rank)] == identifier


# ─── L'héritage de l'émission créée, et le créneau partagé ─

INHERITED = (
	r"« (?P<name>[^»]+) » masque ses sonores, passe en fin de liste au secours « (?P<end>[^»]+) », et a pour secours"
	r" de stream tombé « (?P<stream>[^»]+) »"
)


@given(parsers.re(INHERITED))
def inheritable(empty_database: Connection, name: str, end: str, stream: str) -> None:
	empty_database.execute(
		"UPDATE events SET hide_metadata = true, end_of_list = 'fallback', properties = properties"
		" || jsonb_build_object('end_fallback_event', %s::bigint, 'stream_fallback_event', %s::bigint)"
		" WHERE internal_name = %s",
		(_identifier(empty_database, end), _identifier(empty_database, stream), name),
	)


@then(parsers.re(INHERITED))
def inherited(empty_database: Connection, name: str, end: str, stream: str) -> None:
	found = empty_database.execute(
		"SELECT hide_metadata, end_of_list::text, properties FROM events WHERE internal_name = %s", (name,)
	).fetchone()
	assert found == (
		True,
		"fallback",
		{
			"end_fallback_event": _identifier(empty_database, end),
			"stream_fallback_event": _identifier(empty_database, stream),
		},
	)


@then(parsers.parse("« {name} » laisse décider le masquage, rejoue sa liste, sans secours"))
def nothing_inherited(empty_database: Connection, name: str) -> None:
	found = empty_database.execute(
		"SELECT hide_metadata, end_of_list::text FROM events WHERE internal_name = %s", (name,)
	).fetchone()
	assert found == (None, "replay")


@given(parsers.parse("« {name} » réglée à l'heure du créneau, le mercredi de {start} à {end}, depuis le {day}"))
def at_slot_hour(empty_database: Connection, name: str, start: str, end: str, day: str) -> None:
	"""https://github.com/dascritch/machincast/issues/702."""
	empty_database.execute(
		"UPDATE events SET starts_at = %s, ends_at = %s, recurrence_days = '{wednesday}' WHERE internal_name = %s",
		(date_or_none(f"{day} {start}"), date_or_none(f"{day} {end}"), name),
	)


@then(parsers.parse("l'événement « {name} » a pour nom public « {public_name} »"))
def public_name(empty_database: Connection, name: str, public_name: str) -> None:
	found = empty_database.execute("SELECT public_name FROM events WHERE internal_name = %s", (name,)).fetchone()
	assert found == (public_name,)


@given(parsers.parse("« {name} » revient le lundi et le mercredi, de {start} à {end}"))
def twice_a_week(empty_database: Connection, name: str, start: str, end: str) -> None:
	empty_database.execute(
		"UPDATE events SET recurrence_days = '{monday,wednesday}', starts_at = %s, ends_at = %s WHERE internal_name = %s",
		(date_or_none(f"2026-11-30 {start}"), date_or_none(f"2026-11-30 {end}"), name),
	)


@given("la section des émissions en alternance, dans la fiche d'un événement")
def card_section() -> None:
	def section(data: Any) -> AlternationSection:
		return AlternationSection(data["connection"], data["card"].clock, data["parent"])

	plugins.active().points.subscribe("alternation", "interface.event_card", section)


MODES = {3: "three_weekly", 4: "four_weekly"}


@given(parsers.re(r"l'alternance d'une semaine sur (?P<period>\d) de « (?P<meta>[^»]+) » : (?P<names>«.+»)"))
def every_few_weeks(empty_database: Connection, period: str, meta: str, names: str) -> None:
	ranked: dict[str, int | None] = {}
	candidates: list[int] = []
	for rank, name in enumerate(_names(names), start=1):
		chosen = _identifier(empty_database, name)
		ranked[str(rank)] = chosen
		if chosen not in candidates:
			candidates.append(chosen)
	_update(
		empty_database,
		meta,
		["alternation"],
		{"mode": MODES[int(period)], "candidates": sorted(candidates), "rotation": ranked, "choices": {}},
	)


@given(parsers.re(r"(?P<names>«.+») sont aussi parmi les émissions de « (?P<meta>[^»]+) »$"))
def also_candidates(empty_database: Connection, names: str, meta: str) -> None:
	found = empty_database.execute(
		"SELECT properties -> 'alternation' -> 'candidates' FROM events WHERE internal_name = %s", (meta,)
	).fetchone()
	assert found is not None
	candidates = list(found[0])  # type: ignore[call-overload]
	for name in _names(names):
		candidates.append(_identifier(empty_database, name))
	_update(empty_database, meta, ["alternation", "candidates"], sorted(candidates))


@then(parsers.parse("la récurrence ne se choisit pas, et dit « {tip} »"))
def not_tickable(context: Context, tip: str) -> None:
	box = _section(context).recurrence
	assert not box.isEnabled()
	assert box.toolTip() == tip


@then("la récurrence se choisit")
def tickable(context: Context) -> None:
	assert _section(context).recurrence.isEnabled()


@when("la fiche coche le jour « mercredi » de la récurrence")
def wednesday_ticked(context: Context) -> None:
	_section(context).days_changed(frozenset({2}))


@when("la fiche décoche tous les jours de la récurrence")
def no_day(context: Context) -> None:
	_section(context).days_changed(frozenset())


def _card_section(interface: InterfaceContext, context: Context) -> AlternationSection:
	"""La section de la fiche ouverte, qui devient celle du scénario."""
	found = opened_card(interface).findChild(AlternationSection, "alternation")
	assert isinstance(found, AlternationSection)
	context.section = found
	return found


@then(parsers.re(r"la récurrence de la fiche (?P<state>ne se choisit pas|se choisit)"))
def card_tickable(interface: InterfaceContext, context: Context, state: str) -> None:
	assert _card_section(interface, context).recurrence.isEnabled() == (state == "se choisit")


@when("je coche le jour « mercredi » de la récurrence de la fiche")
def card_wednesday(interface: InterfaceContext) -> None:
	card = opened_card(interface)
	assert isinstance(card, EventCard)
	card.days[2].setChecked(True)


@then(
	parsers.re(
		r"la fiche montre, à la place de l'encadré de la grille, l'encadré « (?P<title>[^»]+) » : « (?P<text>.+) »$"
	)
)
def card_grid_replaced(interface: InterfaceContext, context: Context, title: str, text: str) -> None:
	card = opened_card(interface)
	assert isinstance(card, EventCard)
	section = _card_section(interface, context)
	assert card.ui.grid_group.isHidden()
	assert not section.shared_box.isHidden()
	assert section.shared_box.title() == title
	assert plain(section.shared_text.text()) == text
	top = card.ui.top
	assert top.indexOf(section.shared_box) == top.indexOf(card.ui.grid_group) + 1


@then("la section des émissions en alternance est cachée, et la liste de lecture alignée sur le formulaire")
def section_hidden(interface: InterfaceContext, context: Context) -> None:
	card = opened_card(interface)
	assert isinstance(card, EventCard)
	section = _card_section(interface, context)
	assert section.isHidden()
	assert card.ui.item_group.isVisible()
	group = card.ui.item_group.mapTo(card, QPoint(0, 0)).x()
	caption = card.ui.internal_name_caption.mapTo(card, QPoint(0, 0)).x()
	assert group == caption, (group, caption)


@when("je choisis la récurrence « Créneau en alternance » dans la fiche")
def card_ticks(interface: InterfaceContext, context: Context) -> None:
	_choose(_card_section(interface, context).recurrence, "Créneau en alternance")


@then("la section des émissions en alternance remplace la liste de lecture")
def section_shown(interface: InterfaceContext, context: Context) -> None:
	card = opened_card(interface)
	assert isinstance(card, EventCard)
	assert _card_section(interface, context).isVisible()
	assert card.ui.item_group.isHidden()


@when(parsers.parse("je choisis, dans la fiche, la récurrence « {recurrence} » et la semaine « {week} »"))
def choose_rhythm_in_card(interface: InterfaceContext, context: Context, recurrence: str, week: str) -> None:
	"""https://github.com/dascritch/machincast/issues/712"""
	section = _card_section(interface, context)
	_choose(section.recurrence, recurrence)
	_choose(section.week, week)


@then("la fiche montre l'encadré de la grille")
def card_grid_shown(interface: InterfaceContext, context: Context) -> None:
	card = opened_card(interface)
	assert isinstance(card, EventCard)
	assert not card.ui.grid_group.isHidden()
	assert _card_section(interface, context).shared_box.isHidden()


@then(parsers.re(r"la section remplace l'encadré de la grille par « (?P<text>.+) »$"))
def section_grid(context: Context, text: str) -> None:
	assert context.grid_replaced[-1] is True
	assert plain(_section(context).shared_text.text()) == text


@then("la section laisse l'encadré de la grille")
def section_keeps_grid(context: Context) -> None:
	assert context.grid_replaced[-1] is False


@then("son tableau est :")
def shared_table(context: Context, datatable: list[list[str]]) -> None:
	table = _section(context).shared_table
	headers = []
	for column in range(table.columnCount()):
		header = table.horizontalHeaderItem(column)
		assert header is not None
		headers.append(header.text())
	rows = [headers]
	for row in range(table.rowCount()):
		cells = []
		for column in range(table.columnCount()):
			cell = table.item(row, column)
			assert cell is not None
			cells.append(cell.text())
		rows.append(cells)
	expected = []
	for line in datatable:
		cells = []
		for cell in line:
			cells.append(cell.strip())
		expected.append(cells)
	assert rows == expected


@when(parsers.parse("je double-clique sur la ligne « {name} » du tableau"))
def double_click(context: Context, name: str) -> None:
	table = _section(context).shared_table
	found = []
	for row in range(table.rowCount()):
		cell = table.item(row, 2)
		if (cell is not None) and (cell.text() == name):
			found.append(row)
	(row,) = found
	table.cellDoubleClicked.emit(row, 0)


@then(parsers.parse("l'onglet ouvert est la fiche de l'événement « {name} »"))
def card_opened(interface: InterfaceContext, name: str) -> None:
	card = opened_card(interface)
	assert isinstance(card, EventCard)
	assert card.ui.internal_name.text() == name


@then(parsers.parse("seule la ligne « {name} », l'émission de la fiche, est en gras"))
def bold_row(context: Context, name: str) -> None:
	table = _section(context).shared_table
	bold = []
	for row in range(table.rowCount()):
		cell = table.item(row, 2)
		assert cell is not None
		if cell.font().bold():
			bold.append(cell.text())
	assert bold == [name]


def plain(text: str) -> str:
	"""Le texte d'un libellé en HTML, sans ses balises (https://github.com/dascritch/machincast/issues/661)."""
	return html.unescape(re.sub(r"<[^>]+>", "", text))


# ─── Le rythme d'un événement qui revient (https://github.com/dascritch/machincast/issues/661) ───


@given(parsers.parse("« {name} » au rythme « {mode} », semaine {week:d}"))
def spaced(empty_database: Connection, name: str, mode: str, week: int) -> None:
	_update(empty_database, name, ["alternation"], {"frequency": mode, "week": week})


@given(parsers.parse("« {name} » revient le mardi, au rythme « {mode} », semaine {week:d}"))
def spaced_tuesday(empty_database: Connection, name: str, mode: str, week: int) -> None:
	empty_database.execute(
		"UPDATE events SET recurrence_days = '{tuesday}'::weekday[] WHERE internal_name = %s", (name,)
	)
	spaced(empty_database, name, mode, week)


@given(parsers.parse("la session du « {day} » de « {name} » sautée"))
def skipped(empty_database: Connection, day: str, name: str) -> None:
	empty_database.execute(
		"INSERT INTO event_skips (event_id, day) VALUES (%s, %s)",
		(_identifier(empty_database, name), date.fromisoformat(day)),
	)


@when(parsers.parse("le jour du début de la fiche est le « {day} »"))
def start_day(context: Context, day: str) -> None:
	_section(context).start_changed(date.fromisoformat(day))


@then(parsers.re(r"la récurrence est « (?P<text>[^»]+) », parmi (?P<texts>«.+»)"))
def recurrences(context: Context, text: str, texts: str) -> None:
	box = _section(context).recurrence
	assert (box.currentText(), _texts(box)) == (text, _names(texts))


@then("la semaine ne se choisit pas")
def week_disabled(context: Context) -> None:
	assert not _section(context).week.isEnabled()


@then(parsers.re(r"la semaine est « (?P<text>[^»]+) », parmi (?P<texts>«.+»)"))
def weeks(context: Context, text: str, texts: str) -> None:
	box = _section(context).week
	assert box.isEnabled()
	assert (box.currentText(), _texts(box)) == (text, _names(texts))


@when(parsers.parse("je choisis la semaine « {text} »"))
def choose_week(context: Context, text: str) -> None:
	_choose(_section(context).week, text)


def _week_row(context: Context, when: str) -> int:
	table = _section(context).weeks
	rows = []
	for row in range(table.rowCount()):
		cell = table.item(row, 0)
		if (cell is not None) and (cell.text() == when):
			rows.append(row)
	(row,) = rows
	return row


def _entries(context: Context, row: int) -> list[str]:
	menu = _section(context).week_menu(row)
	found = []
	if menu is not None:
		for action in menu.actions():
			found.append(action.text())
	return found


@then("ses semaines à venir commencent par :")
def coming_weeks(context: Context, datatable: list[list[str]]) -> None:
	table = _section(context).weeks
	found = []
	for row in range(len(datatable) - 1):
		cells = []
		for column in (0, 1):
			cell = table.item(row, column)
			assert cell is not None
			cells.append(cell.text())
		found.append([*cells, ", ".join(_entries(context, row))])
	assert found == datatable[1:]


@when(parsers.parse("je choisis « {entry} » pour la semaine du « {when} »"))
def week_entry(context: Context, entry: str, when: str) -> None:
	menu = _section(context).week_menu(_week_row(context, when))
	assert menu is not None
	chosen = []
	for action in menu.actions():
		if action.text() == entry:
			chosen.append(action)
	(action,) = chosen
	action.trigger()


@then(parsers.parse("la section annonce « {text} »"))
def announced(context: Context, text: str) -> None:
	assert context.announced[-1] == text


@then(parsers.parse("la semaine du « {when} » est « {state} »"))
def week_state(context: Context, when: str, state: str) -> None:
	cell = _section(context).weeks.item(_week_row(context, when), 1)
	assert cell is not None
	assert cell.text() == state


@then(parsers.parse("l'événement « {name} » joue une fois, de « {start} » à « {end} »"))
def once(empty_database: Connection, name: str, start: str, end: str) -> None:
	found = empty_database.execute(
		"SELECT starts_at, ends_at, cardinality(recurrence_days) FROM events WHERE internal_name = %s", (name,)
	).fetchone()
	assert found == (date_or_none(start), date_or_none(end), 0)


@given("les notes du plugin, dans l'onglet Événements")
def events_notes() -> None:
	from machincast_alternation import notes

	plugins.active().points.subscribe(
		"alternation", "interface.events_list", lambda data: notes.notes(data["connection"])
	)


@when("l'onglet Événements est lu")
def events_tab(empty_database: Connection, context: Context) -> None:
	context.lines = event_lines(empty_database, SystemClock())


@when(parsers.parse("la semaine type est lue, du lundi « {first} » au dimanche « {last} »"))
def typical_read(empty_database: Connection, context: Context, first: str, last: str) -> None:
	days = []
	day = date.fromisoformat(first)
	while day <= date.fromisoformat(last):
		days.append(day)
		day = day + timedelta(days=1)
	context.blocks = typical_blocks(empty_database, current_grid(empty_database), days)


@then("elle montre :")
def typical_shown(context: Context, datatable: list[list[str]]) -> None:
	shown = []
	for block in context.blocks:
		shown.append([block.day.isoformat(), block.start.strftime("%H:%M"), block.event.name, block.rhythm or ""])
	assert shown == datatable[1:], shown


@then("elle donne la part de la largeur du créneau :")
def typical_share(context: Context, datatable: list[list[str]]) -> None:
	shown = {}
	for block in context.blocks:
		shown[block.event.name] = [block.event.name, str(block.share or "")]
	assert [shown[line[0]] for line in datatable[1:]] == [list(line) for line in datatable[1:]], shown


@then("il montre :")
def events_shown(context: Context, datatable: list[list[str]]) -> None:
	titles, *lines = datatable
	assert [[context.lines[line[0]][title] for title in titles] for line in lines] == lines


@when(parsers.parse("je clique sur le lien « {name} » de l'encadré « Créneau partagé »"))
def slot_link(interface: InterfaceContext, context: Context, name: str) -> None:
	section = _card_section(interface, context)
	links = re.findall(r'<a href="([^"]+)">' + re.escape(html.escape(name)) + "</a>", section.shared_text.text())
	(link,) = links
	section.shared_text.linkActivated.emit(link)


@then("la fiche ne dit pas que sa liste est vide")
def not_empty_warning(interface: InterfaceContext) -> None:
	card = opened_card(interface)
	assert isinstance(card, EventCard)
	assert card.warning.isHidden(), card.warning.text()


# ─── Vérifier la grille (https://github.com/dascritch/machincast/issues/703) ───


@given("le plugin, qui répond à « Vérifier la grille »")
def answers_check() -> None:
	plugins.active().points.subscribe(
		"alternation", grid_check.POINT, lambda data: cleanup.remnants(data["connection"], data["now"])
	)


@when(parsers.parse("la grille est vérifiée, le « {moment} »"), target_fixture="remnants")
def checked(empty_database: Connection, moment: str) -> list[grid_check.Remnant]:
	return grid_check.plugin_remnants(empty_database, datetime.fromisoformat(moment))


@then("les restes périmés signalés sont :")
def remnants_are(remnants: list[grid_check.Remnant], datatable: list[list[str]]) -> None:
	expected = []
	for row in datatable[1:]:
		expected.append(row[0].strip())
	labels = []
	for remnant in remnants:
		labels.append(remnant.label)
	assert labels == expected


@when("les restes périmés signalés sont retirés")
def removed(empty_database: Connection, remnants: list[grid_check.Remnant]) -> None:
	for remnant in remnants:
		remnant.remove(empty_database)


# ─── Premier jour de la semaine (https://github.com/dascritch/machincast/issues/762) ───


@when(parsers.parse("le créneau revient le mercredi et le dimanche, de {start} à {end}"))
def slot_days(context: Context, start: str, end: str) -> None:
	event = grid.Event(
		1,
		"Créneau",
		grid.Priority.SHOW,
		datetime.fromisoformat(f"2026-12-02T{start}:00+01:00"),
		datetime.fromisoformat(f"2026-12-02T{end}:00+01:00"),
		frozenset({2, 6}),
		datetime.fromisoformat("2026-12-01T00:00:00+01:00"),
	)
	context.slot = sharing.when(event)


@then(parsers.parse("il se dit « {text} »"))
def slot_text(context: Context, text: str) -> None:
	assert context.slot == text


ENGLISH = """
import json
from datetime import datetime
from machincast.shared import grid
from machincast_alternation import labels, sharing
from machincast.shared.grid_postgres import current_grid
start, end = (datetime.fromisoformat(f"2026-12-02T{hour}:00:00+01:00") for hour in (20, 21))
event = grid.Event(1, "Slot", grid.Priority.SHOW, start, end, frozenset({2, 6}), start)
print(json.dumps([
	labels.rank_label(1, None), labels.ranks_label([2, 4], None), labels.rank_label(1, 2),
	labels.cycle_ranks([1], 2), labels.cycle_ranks([1], 4), sharing.when(event), sharing.shown(start),
]))
"""


@then("en anglais, une alternance dit :")
def in_english(datatable: list[list[str]]) -> None:
	assert english(ENGLISH, PLUGIN) == [line[1] for line in datatable]
