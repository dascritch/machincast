"""Étapes du chevauchement de deux événements de même priorité (https://github.com/dascritch/machincast/issues/32)."""

from datetime import datetime

import pytest
from pytest_bdd import given, parsers, scenarios, then

from machincast.shared.grid import DAYS, NEVER, Event, Priority, overlap

# L'étape « le poste à l'heure de Paris » et sa fixture viennent du greffon tests.playback_steps, que tests/conftest.py
# charge. La CI lance integration_ci avec --noconftest : le module les importe ici.
from tests.playback_steps import paris_hour, station_to_paris  # noqa: F401

scenarios("overlaps.feature")


def hour_or_none(text: str) -> datetime | None:
	"""« 2026-10-14 21:30 » en heure du poste, avec fuseau ; aucune heure pour une cellule vide."""
	if text == "":
		return None
	return datetime.fromisoformat(text).astimezone()


@pytest.fixture
def events() -> list[Event]:
	return []


@given("les événements à comparer :")
def to_compare(events: list[Event], datatable: list[list[str]]) -> None:
	headers, *lines = datatable
	for number, values in enumerate(lines, start=1):
		header_list = []
		for header in headers:
			header_list.append(header.strip())
		value_list = []
		for value in values:
			value_list.append(value.strip())
		line = dict(zip(header_list, value_list, strict=True))
		day_list = []
		for day in line["jours"].split(","):
			if day.strip():
				day_list.append(DAYS.index(day.strip()))
		events.append(
			Event(
				id=number,
				name=line["nom"],
				priority=Priority(line["priorité"]),
				start=hour_or_none(line["début"]),
				end=hour_or_none(line["fin"]),
				days=frozenset(day_list),
				modified_at=NEVER,
			)
		)


@then(
	parsers.re(
		r"(?:à partir du « (?P<since>[^»]+) », )?« (?P<name>[^»]+) » chevauche"
		r" (?:rien|« (?P<other>[^»]+) » le « (?P<instant>[^»]+) »)"
	)
)
def overlaps(events: list[Event], since: str | None, name: str, other: str | None, instant: str | None) -> None:
	event_list = []
	for event in events:
		if event.name == name:
			event_list.append(event)
	(place,) = event_list
	others = []
	for event in events:
		if event is not place:
			others.append(event)
	found = overlap(place, others, since=hour_or_none((since) or ("")))
	obtained = None
	if found is not None:
		obtained = (found[0].name, f"{found[1]:%Y-%m-%d %H:%M}")
	expected = None
	if other is not None:
		expected = (other, instant)
	assert obtained == expected
