"""Scénarios des rediffusions (https://github.com/dascritch/machincast/issues/664), et de leurs règles
(https://github.com/dascritch/machincast/issues/917).

Ceux des règles (rerun_rules.feature) se jouent sur une grille en mémoire, sans PostgreSQL, la section de la fiche
ouverte seule, à une heure fixe. Pour les autres, les événements sont en base de test ; le plugin s'abonne aux points des
plugins du binaire (machincast.plugins.active), que tests/conftest.py remet à vide après chaque scénario, comme le plugin
« alternation » quand un scénario le charge.
"""

import json
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any

import machincast_rerun
import psycopg
import pytest
from machincast_alternation import rotation
from machincast_alternation.alternations_postgres import PostgresAlternations
from machincast_alternation.section import AlternationSection
from machincast_push.antenna import Show, grid_shows
from machincast_push.push_postgres import PostgresPush
from machincast_rerun import notes, replay
from machincast_rerun.reruns_postgres import PostgresReruns
from machincast_rerun.reruns_repository import RerunsRepository
from machincast_rerun.section import RerunLine, RerunSection
from PySide6.QtCore import QTime
from PySide6.QtWidgets import QComboBox, QFormLayout, QLabel, QPushButton
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot
from rerun_doubles import InMemoryReruns
from tests.english import english
from tests.event_lines import event_lines
from tests.interface_steps import Context as InterfaceContext
from tests.interface_steps import date_or_none, opened_card

from conftest import PLUGIN
from machincast import plugins
from machincast.clock import FixedClock
from machincast.i18n import short_date
from machincast.interface.card import Refusal
from machincast.interface.event_card import EventCard
from machincast.shared import grid
from machincast.shared.grid_postgres import current_grid

scenarios(
	str(PLUGIN / "tests" / "features" / "rerun.feature"),
	str(PLUGIN / "tests" / "features" / "rerun_rules.feature"),
)

Connection = psycopg.Connection[tuple[object, ...]]
DAYS = {"lundi": "monday", "mardi": "tuesday", "mercredi": "wednesday", "jeudi": "thursday"}


def _nowhere(name: str) -> int:
	raise LookupError(name)


@dataclass
class Context:
	stored: InMemoryReruns = field(default_factory=InMemoryReruns)
	repository: RerunsRepository = field(default_factory=InMemoryReruns)
	"""Le dépôt du scénario : en mémoire, celui de stored, ou sur la base de test."""
	find: Callable[[str], int] = field(default_factory=lambda: _nowhere)
	"""L'identifiant d'un événement, par son nom interne."""
	read: list[grid.Event] = field(default_factory=list)
	section: RerunSection | None = None
	settings: list[bool] = field(default_factory=list)
	opened: list[tuple[str, int, str]] = field(default_factory=list)
	lines: dict[str, dict[str, str]] = field(default_factory=dict)


@pytest.fixture
def context() -> Context:
	return Context()


def _identifier(connection: Connection, name: str) -> int:
	found = connection.execute("SELECT id FROM events WHERE internal_name = %s", (name,)).fetchone()
	assert found is not None, name
	return int(str(found[0]))


def _names(text: str) -> list[str]:
	return re.findall(r"« ([^»]+) »", text)


def _texts(box: QComboBox) -> list[str]:
	found = []
	for index in range(box.count()):
		found.append(box.itemText(index))
	return found


def _choose(box: QComboBox, text: str) -> None:
	index = box.findText(text)
	assert index >= 0, (text, _texts(box))
	box.setCurrentIndex(index)


# ─── Étant donné ───────────────────────────────────────────


@given("les événements en mémoire :")
def events_in_memory(context: Context, datatable: list[list[str]]) -> None:
	def find(name: str) -> int:
		identifiers = {event.name: event.id for event in context.stored.everything()}
		return identifiers[name]

	context.repository, context.find = context.stored, find
	for name, priority, start, end, days in datatable[1:]:
		context.stored.add(
			grid.Event(
				0,
				name.strip(),
				grid.Priority(priority.strip()),
				date_or_none(start.strip()),
				date_or_none(end.strip()),
				frozenset(grid.DAYS.index(day) for day in days.split()),
				grid.NEVER,
			)
		)


@given("les événements :")
def events(empty_database: Connection, context: Context, datatable: list[list[str]]) -> None:
	context.repository = PostgresReruns(empty_database)
	context.find = lambda name: _identifier(empty_database, name)
	for name, priority, start, end, days in datatable[1:]:
		day_list = []
		if days.strip():
			day_list.append(days.strip())
		empty_database.execute(
			"INSERT INTO events (internal_name, priority, starts_at, ends_at, recurrence_days)"
			" VALUES (%s, %s, %s, %s, %s::weekday[])",
			(name.strip(), priority.strip(), date_or_none(start.strip()), date_or_none(end.strip()), day_list),
		)


@given("le plugin des rediffusions, chargé")
def loaded() -> None:
	plugins.active().points.subscribe("rerun", "grid.substitutions", lambda _data: replay.substitution())


@given("le plugin des émissions en alternance, chargé")
def alternation_loaded() -> None:
	plugins.active().points.subscribe("alternation", "grid.substitutions", lambda _data: rotation.substitution())


@given("le plugin des rediffusions, chargé dans l'interface")
def loaded_in_interface() -> None:
	machincast_rerun.register(_Loaded("Machin_interface"))  # type: ignore[arg-type]


def _properties(connection: Connection, name: str, value: dict[str, Any]) -> None:
	connection.execute(
		"UPDATE events SET properties = properties || %s::jsonb WHERE internal_name = %s", (json.dumps(value), name)
	)


@given(
	parsers.re(
		r"la rediffusion « (?P<name>[^»]+) » de « (?P<source>[^»]+) », J\+(?P<offset>\d+), le (?P<day>\w+) de"
		r" (?P<start>\d\d:\d\d) à (?P<end>\d\d:\d\d), (?P<mode>ses mêmes sonores|sa liste)$"
	)
)
def rerun_event(
	empty_database: Connection, name: str, source: str, offset: str, day: str, start: str, end: str, mode: str
) -> None:
	"""Le premier jour de la semaine nommée, à partir du lundi 30 novembre 2026."""
	weekday = list(DAYS.values()).index(DAYS[day])
	first = date(2026, 11, 30) + timedelta(days=weekday)
	stored = {
		"source": _identifier(empty_database, source),
		"offset": int(offset),
		"sounds": mode == "ses mêmes sonores",
	}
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


@given(
	parsers.re(
		r"en mémoire, la rediffusion « (?P<name>[^»]+) » de « (?P<source>[^»]+) », J\+(?P<offset>\d+), le (?P<day>\w+) de"
		r" (?P<start>\d\d:\d\d) à (?P<end>\d\d:\d\d), (?P<mode>ses mêmes sonores|sa liste)$"
	)
)
def rerun_in_memory(
	context: Context, name: str, source: str, offset: str, day: str, start: str, end: str, mode: str
) -> None:
	weekday = list(DAYS.values()).index(DAYS[day])
	first = date(2026, 11, 30) + timedelta(days=weekday)
	starts_at, ends_at = date_or_none(f"{first} {start}"), date_or_none(f"{first} {end}")
	assert (starts_at is not None) and (ends_at is not None)
	rerun = replay.Rerun(context.find(source), int(offset), sounds=mode == "ses mêmes sonores")
	context.stored.create(replay.Planned(name, grid.Priority.SHOW, starts_at, ends_at, frozenset({weekday}), rerun))


@given(parsers.parse("en mémoire, la rediffusion « {name} » d'un événement effacé"))
def orphan_in_memory(context: Context, name: str) -> None:
	start = datetime(2026, 12, 1, 20).astimezone()
	context.stored.create(replay.Planned(name, grid.Priority.SHOW, start, start, frozenset(), replay.Rerun(999, 1)))


@given(parsers.parse("« {name} » est supprimé en mémoire"))
def deleted_in_memory(context: Context, name: str) -> None:
	context.stored.delete(context.find(name), datetime(2026, 11, 1).astimezone())


@given(parsers.parse("la session du « {day} » de « {name} » est annulée"))
def cancelled(empty_database: Connection, day: str, name: str) -> None:
	empty_database.execute(
		"INSERT INTO event_skips (event_id, day) VALUES (%s, %s)", (_identifier(empty_database, name), day)
	)


@given(parsers.re(r"l'alternance de « (?P<meta>[^»]+) » : (?P<ranks>«.+»)$"))
def alternation(empty_database: Connection, meta: str, ranks: str) -> None:
	candidates = []
	rotation_ranks = {}
	for rank, name in enumerate(_names(ranks), start=1):
		identifier = _identifier(empty_database, name)
		if identifier not in candidates:
			candidates.append(identifier)
		rotation_ranks[str(rank)] = identifier
	_properties(
		empty_database,
		meta,
		{"alternation": {"mode": "monthly", "candidates": candidates, "rotation": rotation_ranks}},
	)


@given(parsers.parse("« {name} » ne joue qu'une semaine sur deux, la semaine paire"))
def fortnightly(empty_database: Connection, name: str) -> None:
	"""https://github.com/dascritch/machincast/issues/661 : la semaine ISO paire."""
	_properties(empty_database, name, {"alternation": {"frequency": "fortnightly", "week": 2}})


# ─── La grille ─────────────────────────────────────────────


@when("la grille est lue")
def read(empty_database: Connection, context: Context) -> None:
	context.read = current_grid(empty_database).grid()


def _moment(text: str) -> datetime:
	return datetime.fromisoformat(text)


def _active(context: Context, instant: str) -> grid.Occurrence | None:
	return grid.active_event(context.read, _moment(instant).astimezone())


@then(
	parsers.re(
		r"à « (?P<instant>[^»]+) », l'événement actif est « (?P<name>[^»]+) », de « (?P<start>[^»]+) » à"
		r" « (?P<end>[^»]+) »$"
	)
)
def active(context: Context, instant: str, name: str, start: str, end: str) -> None:
	found = _active(context, instant)
	assert found is not None
	assert (found.event.name, found.start, found.end) == (name, _moment(start), _moment(end))


@then(parsers.parse("à « {instant} », le fil musical « {name} » joue"))
def background(context: Context, instant: str, name: str) -> None:
	found = _active(context, instant)
	assert (found is not None) and (found.event.name == name), found


@then(
	parsers.re(
		r"à « (?P<instant>[^»]+) », il rejoue (?P<mode>les mêmes sonores|la liste) de la session de « (?P<name>[^»]+) »"
		r" du « (?P<day>[^»]+) »$"
	)
)
def replays(empty_database: Connection, context: Context, instant: str, mode: str, name: str, day: str) -> None:
	found = _active(context, instant)
	assert found is not None
	replay_found = found.event.replaying
	assert replay_found is not None
	assert (replay_found.event, replay_found.day, replay_found.sounds) == (
		_identifier(empty_database, name),
		date.fromisoformat(day),
		mode == "les mêmes sonores",
	)


@given(parsers.parse("le nom public de « {name} » est « {public} »"))
def public_name(empty_database: Connection, name: str, public: str) -> None:
	empty_database.execute("UPDATE events SET public_name = %s WHERE internal_name = %s", (public, name))


@when(parsers.parse("le calendrier exporté est lu, le « {moment} »"), target_fixture="exported")
def exported(empty_database: Connection, moment: str) -> tuple[Show, ...]:
	"""La grille que publie le plugin « push » (https://github.com/dascritch/machincast/issues/303)."""
	return grid_shows(PostgresPush(empty_database), datetime.fromisoformat(moment).astimezone())


@then(
	parsers.re(
		r"il montre « (?P<name>[^»]+) », (?:rediffusion du « (?P<rerun>[^»]+) »|sans rediffusion),"
		r" le « (?P<start>[^»]+) »$"
	)
)
def exported_show(exported: tuple[Show, ...], name: str, rerun: str | None, start: str) -> None:
	shown = []
	for show in exported:
		day = None
		if show.rerun is not None:
			day = short_date(show.rerun.date())
		shown.append((show.name, day, show.start))
	assert (name, rerun, date_or_none(start)) in shown, shown


# ─── La section ────────────────────────────────────────────


def _open(context: Context, qtbot: QtBot, identifier: int, moment: str) -> None:
	clock = FixedClock(datetime.fromisoformat(moment).astimezone())
	section = RerunSection(context.repository, clock)
	qtbot.addWidget(section)
	section.replaces_settings.connect(context.settings.append)
	section.opens.connect(lambda category, number, name: context.opened.append((category, number, name)))
	section.read(identifier)
	section.show()
	context.section = section


def _section(context: Context) -> RerunSection:
	assert context.section is not None
	return context.section


@when(parsers.parse("j'ouvre la section des rediffusions de « {name} », le « {moment} »"))
def open_section(context: Context, qtbot: QtBot, name: str, moment: str) -> None:
	_open(context, qtbot, context.find(name), moment)


@when("j'ajoute une rediffusion")
def add(context: Context) -> None:
	_section(context).add_line()


def _set(line: RerunLine, offset: str, hour: str, mode: str, when_text: str) -> None:
	_choose(line.offset, offset)
	hours, minutes = hour.split(":")
	line.hour.setTime(QTime(int(hours), int(minutes)))
	_choose(line.mode, mode)
	_choose(line.when, when_text)


@when(
	parsers.re(
		r"j'ajoute une rediffusion, « (?P<offset>[^»]+) » à (?P<hour>\d\d:\d\d), « (?P<mode>[^»]+) »,"
		r" « (?P<when_text>[^»]+) »$"
	)
)
def add_set(context: Context, offset: str, hour: str, mode: str, when_text: str) -> None:
	_set(_section(context).add_line(), offset, hour, mode, when_text)


@then(parsers.re(r"les boutons de la section sont (?P<labels>«.+»)$"))
def buttons(context: Context, labels: str) -> None:
	shown = [button.text() for button in _section(context).findChildren(QPushButton)]
	assert sorted(shown) == sorted(_names(labels))


@then(parsers.re(r"ses jours sont (?P<labels>«.+»)$"))
def offsets(context: Context, labels: str) -> None:
	assert _texts(_section(context).lines[-1].offset) == _names(labels)


@then(
	parsers.re(
		r"elle propose « (?P<each>[^»]+) », puis une seule fois après les sessions du « (?P<first>[^»]+) »,"
		r" du « (?P<second>[^»]+) »…$"
	)
)
def sessions_offered(context: Context, each: str, first: str, second: str) -> None:
	shown = _texts(_section(context).lines[-1].when)
	assert shown[:3] == [
		each,
		f"Une seule fois, après la session du {first}",
		f"Une seule fois, après la session du {second}",
	], shown
	assert len(shown) == 9, shown


@when("la section s'enregistre")
def save(context: Context) -> None:
	section = _section(context)
	assert section.identifier is not None
	section.write(section.identifier)


@then(parsers.parse("la section refuse l'enregistrement : « {message} »"))
def refused(context: Context, message: str) -> None:
	section = _section(context)
	assert section.identifier is not None
	with pytest.raises(Refusal) as refusal:
		section.write(section.identifier)
	assert str(refusal.value) == message


@then(
	parsers.re(
		r"l'événement « (?P<name>[^»]+) » est une émission, du « (?P<start>[^»]+) » au « (?P<end>[^»]+) »,"
		r" (?:le « (?P<day>[^»]+) »|sans jour)$"
	)
)
def created(context: Context, name: str, start: str, end: str, day: str | None) -> None:
	found = context.repository.event(context.find(name))
	assert found is not None, name
	days = []
	if day is not None:
		days.append(grid.DAYS.index(day))
	assert (found.priority, found.start, found.end, found.days, found.deleted_at) == (
		grid.Priority.SHOW,
		date_or_none(start),
		date_or_none(end),
		frozenset(days),
		None,
	)


@then(
	parsers.re(
		r"ses propriétés sont la rediffusion de « (?P<source>[^»]+) », J\+(?P<offset>\d+),"
		r" (?P<mode>ses mêmes sonores|sa liste)$"
	)
)
def stored(context: Context, source: str, offset: str, mode: str) -> None:
	(rerun,) = context.repository.reruns(context.find(source))
	assert replay.read(rerun.properties) == replay.Rerun(
		context.find(source), int(offset), sounds=mode == "ses mêmes sonores"
	)


@then(
	parsers.re(
		r"elle montre « (?P<offset>[^»]+) » à (?P<hour>\d\d:\d\d), « (?P<mode>[^»]+) », « (?P<when_text>[^»]+) »$"
	)
)
def shown_line(context: Context, offset: str, hour: str, mode: str, when_text: str) -> None:
	shown = []
	for line in _section(context).lines:
		shown.append(
			(
				line.offset.currentText(),
				line.hour.time().toString("HH:mm"),
				line.mode.currentText(),
				line.when.currentText(),
			)
		)
	assert (offset, hour, mode, when_text) in shown, shown


@when(parsers.parse("je règle la première rediffusion à {hour}"))
def first_hour(context: Context, hour: str) -> None:
	hours, minutes = hour.split(":")
	_section(context).lines[0].hour.setTime(QTime(int(hours), int(minutes)))


@when("je retire la seconde rediffusion")
def remove_second(context: Context) -> None:
	second = _section(context).lines[1]
	second.removed.emit(second)


@then(parsers.parse("l'événement « {name} » est supprimé"))
def deleted(context: Context, name: str) -> None:
	found = context.repository.event(context.find(name))
	assert (found is not None) and (found.deleted_at is not None)


@then(parsers.parse("« {name} » a {count:d} rediffusion"))
def rerun_count(context: Context, name: str, count: int) -> None:
	assert len(context.repository.reruns(context.find(name))) == count


@then(parsers.parse("« {name} » n'a pas de rediffusion"))
def no_rerun(context: Context, name: str) -> None:
	rerun_count(context, name, 0)


@then(parsers.re(r"l'encart des rediffusions (?P<state>se montre|ne se montre pas)$"))
def section_visible(context: Context, state: str) -> None:
	assert _section(context).box.isHidden() == (state == "ne se montre pas")


@then("la section fixe les réglages de l'événement")
def settings_fixed(context: Context) -> None:
	assert context.settings == [True]
	assert _section(context).box.isHidden()


@then(parsers.parse("elle dit « {text} »"))
def says(context: Context, text: str) -> None:
	shown = re.sub(r"<[^>]+>", "", _section(context).info.text())
	assert shown == text


@when("je clique sur le nom de la source")
def click_source(context: Context) -> None:
	link = re.search(r'href="([^"]+)"', _section(context).info.text())
	assert link is not None
	_section(context).info.linkActivated.emit(link.group(1))


@then(parsers.parse("la section ouvre la fiche de l'événement « {name} »"))
def opens_card(context: Context, name: str) -> None:
	assert context.opened == [("event", context.find(name), name)]


@given("les sections des rediffusions et des émissions en alternance, dans la fiche d'un événement")
def card_sections() -> None:
	def alternation_section(data: Any) -> AlternationSection:
		return AlternationSection(data["repository"], data["card"].clock, data["parent"])

	loaded_in_interface()
	plugins.active().points.repository("alternation", PostgresAlternations)
	plugins.active().points.subscribe("alternation", "interface.event_card", alternation_section)


def _event_card(interface: InterfaceContext) -> EventCard:
	card = opened_card(interface)
	assert isinstance(card, EventCard)
	return card


def _form_labels(card: EventCard) -> list[str]:
	form = card.ui.form
	found = []
	for row in range(form.rowCount()):
		label = form.itemAt(row, QFormLayout.ItemRole.LabelRole)
		if (form.isRowVisible(row)) and (label is not None) and (isinstance(label.widget(), QLabel)):
			text = label.widget()
			assert isinstance(text, QLabel)
			found.append(text.text().replace("&", ""))
	return found


@then("la fiche ne montre que son nom interne, sa grille et la section des rediffusions")
def rerun_card(interface: InterfaceContext) -> None:
	card = _event_card(interface)
	alternation_box = card.findChild(AlternationSection, "alternation")
	rerun_box = card.findChild(RerunSection, "rerun")
	assert (alternation_box is not None) and (rerun_box is not None)
	assert _form_labels(card) == ["Nom interne"]
	assert (card.ui.item_group.isHidden(), card.ui.grid_group.isHidden()) == (True, False)
	assert (alternation_box.isHidden(), alternation_box.recurrence_box.isHidden()) == (True, True)
	assert (rerun_box.isHidden(), rerun_box.info.isHidden(), rerun_box.box.isHidden()) == (False, False, True)


def _reruns(interface: InterfaceContext) -> RerunSection:
	found = _event_card(interface).findChild(RerunSection, "rerun")
	assert found is not None
	return found


@when(
	parsers.re(
		r"j'ajoute dans la fiche une rediffusion, « (?P<offset>[^»]+) » à (?P<hour>\d\d:\d\d), « (?P<mode>[^»]+) »,"
		r" « (?P<when_text>[^»]+) »$"
	)
)
def add_in_card(interface: InterfaceContext, offset: str, hour: str, mode: str, when_text: str) -> None:
	_set(_reruns(interface).add_line(), offset, hour, mode, when_text)


@when(parsers.parse("je règle dans la fiche la première rediffusion à {hour}"))
def first_hour_in_card(interface: InterfaceContext, hour: str) -> None:
	_reruns(interface).lines[0].hour.setTime(QTime.fromString(hour, "HH:mm"))


@when(parsers.re(r"je (?P<gesture>coche|décoche) la fin de la fiche"))
def tick_end(interface: InterfaceContext, gesture: str) -> None:
	_event_card(interface).ui.has_end.setChecked(gesture == "coche")


@then(parsers.re(r"la fiche (?P<shown>montre|ne montre pas) la section des rediffusions"))
def section_shown(interface: InterfaceContext, shown: str) -> None:
	card = _event_card(interface)
	rerun_box = card.findChild(RerunSection, "rerun")
	assert rerun_box is not None
	visible = shown == "montre"
	assert (rerun_box.isVisibleTo(card), rerun_box.box.isVisibleTo(card)) == (visible, visible)


@then("la fiche montre sa liste, la section des rediffusions et le rythme de l'alternance")
def source_card(interface: InterfaceContext) -> None:
	card = _event_card(interface)
	alternation_box = card.findChild(AlternationSection, "alternation")
	rerun_box = card.findChild(RerunSection, "rerun")
	assert (alternation_box is not None) and (rerun_box is not None)
	assert "Nom public" in _form_labels(card)
	assert (card.ui.item_group.isHidden(), alternation_box.recurrence_box.isHidden()) == (False, False)
	assert (rerun_box.box.isHidden(), rerun_box.info.isHidden()) == (False, True)


# ─── L'onglet Événements ───────────────────────────────────


@when("l'onglet Événements est lu")
def events_tab(empty_database: Connection, context: Context) -> None:
	context.lines = event_lines(empty_database, FixedClock(datetime(2026, 12, 1, 10).astimezone()))


@then(parsers.parse("« {name} » a pour récurrence « {recurrence} », sans anomalie"))
def note_shown(context: Context, name: str, recurrence: str) -> None:
	line = context.lines[name]
	assert (line["Récurrence"], line["Anomalie"], line["⚠️"]) == (recurrence, "", "")


@then(parsers.parse("l'onglet Événements note « {recurrence} » pour « {name} »"))
def noted(context: Context, recurrence: str, name: str) -> None:
	note = notes.notes(context.repository)[context.find(name)]
	assert (note.recurrence, note.replaces_items) == (recurrence, True)


@then("il ne note rien pour les autres événements")
def nothing_else_noted(context: Context) -> None:
	assert len(notes.notes(context.repository)) == 2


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

	def on(self, point: str, _function: Any) -> None:
		self.registered.points.append(point)

	def repository(self, _build: Any) -> None:
		"""Aucun point n'est appelé."""


class _Loaded:
	"""Le plugin abonné aux points du binaire, sauf à ceux où il l'est déjà."""

	def __init__(self, executable: str) -> None:
		self.context = _Context(executable)
		self.points = plugins.active().points

	def on(self, point: str, function: Any) -> None:
		if "rerun" not in self.points.subscribers(point):
			self.points.subscribe("rerun", point, function)

	def repository(self, build: Any) -> None:
		self.points.repository("rerun", build)


@pytest.fixture
def registered() -> Registered:
	return Registered()


@when(parsers.parse("le plugin des rediffusions s'enregistre dans « {executable} »"))
def register(registered: Registered, executable: str) -> None:
	machincast_rerun.register(_Plugin(_Context(executable), registered))  # type: ignore[arg-type]


@then(parsers.re(r"il s'abonne seulement à (?P<points>.+)"))
def subscribed(registered: Registered, points: str) -> None:
	assert registered.points == _names(points)


ENGLISH = """
import json
from machincast_rerun.section import offset_label
from machincast.shared.grid_postgres import current_grid
print(json.dumps([offset_label(offset, 5) for offset in range(3)]))
"""


@then(parsers.re(r"en anglais, la rediffusion d'un samedi se propose (?P<labels>«.+»)"))
def in_english(labels: str) -> None:
	assert english(ENGLISH, PLUGIN) == re.findall(r"« ([^»]+) »", labels)
