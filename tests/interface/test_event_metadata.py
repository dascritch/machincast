"""Scénarios du point des métadonnées d'un événement (https://github.com/dascritch/machincast/issues/649).

Les plugins des scénarios s'abonnent au point « grid.event_metadata » des plugins du binaire
(machincast.plugins.active), que tests/conftest.py remet à vide après chaque scénario.
"""

import json
from typing import Any

from pytest_bdd import given, parsers, scenarios, then

from machincast import plugins
from machincast.shared import metadata

scenarios("event_metadata.feature")


@given(
	parsers.re(
		r"le plugin « (?P<name>[^»]+) » qui répond (?P<for_event>.+) pour l'événement (?P<event>\d+), et"
		r" (?P<without>.+) sans événement"
	)
)
def answering(name: str, for_event: str, event: str, without: str) -> None:
	by_event = json.loads(for_event)
	fields = json.loads(without)

	def answer(data: dict[str, Any]) -> object:
		if data["event"] is None:
			return fields
		if data["event"] == int(event):
			return by_event
		return {}

	plugins.active().points.subscribe(name, metadata.EVENT_METADATA, answer)


@then(parsers.parse("les métadonnées de l'événement {event:d} sont {expected}"))
def event_values(event: int, expected: str) -> None:
	assert metadata.event_metadata(event) == json.loads(expected)


@then(parsers.parse("les champs de métadonnées sont {expected}"))
def field_values(expected: str) -> None:
	assert metadata.fields() == json.loads(expected)
