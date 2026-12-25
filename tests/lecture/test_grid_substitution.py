"""Scénarios de l'événement qui joue une occurrence, choisi par un plugin
(https://github.com/dascritch/machincast/issues/608).

Les événements sont en base de test ; le plugin est imité par un abonné au point « grid.substitutions » des plugins
du binaire (machincast.plugins.active), que tests/conftest.py remet à vide après chaque scénario.
"""

import logging
import re
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from machincast import plugins
from machincast.plugins.points import CORE
from machincast.shared import grid
from machincast.shared.grid import Event, Replay, Substitution
from machincast.shared.grid_postgres import current_grid
from tests.interface_steps import Connection, date_or_none

scenarios("grid_substitution.feature")

POINT = "grid.substitutions"


@dataclass
class Context:
	names: dict[str, int] = field(default_factory=dict)
	choosing: bool = True
	read: list[Event] = field(default_factory=list)


@pytest.fixture
def context() -> Context:
	return Context()


@given("les événements de la grille :")
def grid_events(empty_database: Connection, context: Context, datatable: list[list[str]]) -> None:
	for name, priority, start, end, days in datatable[1:]:
		day_list = "{" + days.strip() + "}"
		found = empty_database.execute(
			"INSERT INTO events (internal_name, priority, starts_at, ends_at, recurrence_days)"
			" VALUES (%s, %s, %s, %s, %s::weekday[]) RETURNING id",
			(name.strip(), priority.strip(), date_or_none(start.strip()), date_or_none(end.strip()), day_list),
		).fetchone()
		assert found is not None
		context.names[name.strip()] = int(str(found[0]))


@given(
	parsers.re(
		r"le plugin « alternance » qui fait jouer « (?P<meta>[^»]+) » par « (?P<first>[^»]+) » le premier mercredi"
		r" du mois, par « (?P<other>[^»]+) » sinon"
	)
)
def alternation(context: Context, meta: str, first: str, other: str) -> None:
	def hidden(event: Event) -> frozenset[int]:
		if (not context.choosing) or (event.id != context.names[meta]):
			return frozenset()
		return frozenset({context.names[first], context.names[other]})

	def playing(event: Event, day: date) -> int | None:
		if (not context.choosing) or (event.id != context.names[meta]):
			return None
		if day.day <= 7:
			return context.names[first]
		return context.names[other]

	plugins.active().points.subscribe("alternance", POINT, lambda _data: Substitution(hidden, playing))


@given(parsers.parse("le plugin « quinzaine » qui ne fait jouer « {name} » que les semaines paires"))
def fortnight(context: Context, name: str) -> None:
	"""https://github.com/dascritch/machincast/issues/661 : Substitution.occurs."""

	def occurs(event: Event, day: date) -> bool | None:
		if event.id != context.names[name]:
			return None
		return day.isocalendar().week % 2 == 0

	plugins.active().points.subscribe(
		"quinzaine", POINT, lambda _data: Substitution(lambda _event: frozenset(), lambda _event, _day: None, occurs)
	)


def _replaying(rerun: int, source: int, days: int) -> Substitution:
	"""Une rediffusion : rerun rejoue la session de source qui a commencé tant de jours avant
	(https://github.com/dascritch/machincast/issues/691)."""

	def replaying(event: Event, day: date) -> Replay | None:
		if event.id != rerun:
			return None
		return Replay(source, day - timedelta(days=days))

	return Substitution(lambda _event: frozenset(), lambda _event, _day: None, replaying=replaying)


@given(
	parsers.re(
		r"le plugin « rediffusion » qui fait rejouer à « (?P<rerun>[^»]+) » la session de « (?P<source>[^»]+) »"
		r" (?:de la veille|de (?P<days>\d+) jours avant)$"
	)
)
def rerun(context: Context, rerun: str, source: str, days: str | None) -> None:
	found = _replaying(context.names[rerun], context.names[source], int((days) or ("1")))
	plugins.active().points.subscribe("rediffusion", POINT, lambda _data: found)


@given(parsers.parse("le plugin « rediffusion » qui fait rejouer à « {rerun} » la session d'un événement inconnu"))
def lost_rerun(context: Context, rerun: str) -> None:
	found = _replaying(context.names[rerun], -1, 1)
	plugins.active().points.subscribe("rediffusion", POINT, lambda _data: found)


@then(parsers.parse("à « {instant} », l'occurrence rejoue la session de « {name} » du « {day} »"))
def replays(context: Context, instant: str, name: str, day: str) -> None:
	found = grid.active_event(context.read, _moment(instant).astimezone())
	assert found is not None
	replay = found.event.replaying
	assert replay is not None
	assert (replay.event, replay.day) == (context.names[name], date.fromisoformat(day))


@then(parsers.parse("à « {instant} », l'occurrence ne rejoue aucune session"))
def replays_nothing(context: Context, instant: str) -> None:
	found = grid.active_event(context.read, _moment(instant).astimezone())
	assert found is not None
	assert found.event.replaying is None


@given(parsers.parse("la session du « {day} » de « {name} » est sautée"))
def skipped(empty_database: Connection, context: Context, day: str, name: str) -> None:
	empty_database.execute("INSERT INTO event_skips (event_id, day) VALUES (%s, %s)", (context.names[name], day))


@given("le plugin « alternance » qui ne choisit rien")
def nothing_chosen(context: Context) -> None:
	"""Ni choix, ni événement hors grille : il ne fait jouer personne."""
	context.choosing = False


@given(parsers.parse("« {name} » a les propriétés « {properties} »"))
def with_properties(empty_database: Connection, context: Context, name: str, properties: str) -> None:
	"""{Invité} y désigne cet événement, par son identifiant."""
	for named, identifier in context.names.items():
		properties = properties.replace(f"{{{named}}}", str(identifier))
	empty_database.execute("UPDATE events SET properties = %s::jsonb WHERE internal_name = %s", (properties, name))


@when(parsers.parse("la grille est lue à partir du « {instant} »"))
def read_since(empty_database: Connection, context: Context, instant: str) -> None:
	context.read = current_grid(empty_database).coming_grid(_moment(instant).astimezone())


@when("la grille est lue")
def read(empty_database: Connection, context: Context, caplog: pytest.LogCaptureFixture) -> None:
	caplog.set_level(logging.WARNING, logger="machincast.shared.grid")
	context.read = current_grid(empty_database).grid()


def _moment(text: str) -> datetime:
	return datetime.fromisoformat(text)


@then(
	parsers.re(
		r"à « (?P<instant>[^»]+) », l'événement actif est « (?P<name>[^»]+) », de « (?P<start>[^»]+) » à"
		r" « (?P<end>[^»]+) », de priorité « (?P<priority>[^»]+) »"
	)
)
def active(context: Context, instant: str, name: str, start: str, end: str, priority: str) -> None:
	found = grid.active_event(context.read, _moment(instant).astimezone())
	assert found is not None
	assert (found.event.name, found.start, found.end, found.event.priority) == (
		name,
		_moment(start),
		_moment(end),
		grid.Priority(priority),
	)
	assert found.key == (context.names[name], _moment(start))


@then(parsers.parse("à « {instant} », aucun événement n'est actif"))
def none_active(context: Context, instant: str) -> None:
	assert grid.active_event(context.read, _moment(instant).astimezone()) is None


@then(parsers.re(r"la grille lue n'a que (?P<names>«.+»)"))
def only(context: Context, names: str) -> None:
	found = []
	for event in context.read:
		found.append(event.name)
	assert found == re.findall(r"« ([^»]+) »", names)


@then(parsers.re(r"le calendrier du « (?P<first>[^»]+) » au « (?P<last>[^»]+) » montre (?P<shown>.+)"))
def calendar(context: Context, first: str, last: str, shown: str) -> None:
	found = []
	for planned in grid.plan(context.read, _moment(first), _moment(last)):
		assert planned.start is not None
		found.append((planned.occurrence.event.name, planned.start))
	expected = []
	for name, start in re.findall(r"« ([^»]+) » le « ([^»]+) »", shown):
		expected.append((name, _moment(start)))
	assert found == expected


@then(parsers.parse("le point « {point} » est un point du cœur"))
def core_point(point: str) -> None:
	assert point in CORE
	assert "machincast.shared.grid.Substitution" in CORE[point]


@then(
	parsers.re(
		r"les sessions de « (?P<name>[^»]+) » du « (?P<first>[^»]+) » au « (?P<last>[^»]+) » commencent les (?P<starts>«.+»)"
	)
)
def spaced_sessions(context: Context, name: str, first: str, last: str, starts: str) -> None:
	events = []
	for each in context.read:
		if each.name == name:
			events.append(each)
	(event,) = events
	found = []
	for start, _end in grid.sessions(event, date.fromisoformat(first), date.fromisoformat(last)):
		found.append(f"{start:%Y-%m-%d %H:%M}")
	assert found == re.findall(r"« ([^»]+) »", starts)


@then(
	parsers.re(
		r"à « (?P<instant>[^»]+) », la session rejouée va du « (?P<start>[^»]+) » au « (?P<end>[^»]+) »,"
		r" le créneau de « [^»]+ »$"
	)
)
def replayed_session(context: Context, instant: str, start: str, end: str) -> None:
	"""https://github.com/dascritch/machincast/issues/692 : où lire les sonores de la session rejouée."""
	found = grid.active_event(context.read, _moment(instant).astimezone())
	assert found is not None
	replay = found.event.replaying
	assert replay is not None
	assert (replay.start, replay.end) == (_moment(start), _moment(end))
