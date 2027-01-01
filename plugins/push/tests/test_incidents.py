"""Scénarios des incidents envoyés par le plugin « push » (https://github.com/dascritch/machincast/issues/687).

La surveillance du log (machincast_push.log_watch) avance pas à pas, à l'horloge du scénario, et envoie dans le même fil ;
les autres étapes sont dans push_steps.py."""

import dataclasses
from datetime import time, timedelta

import pytest
from machincast_push import model
from machincast_push.log_watch import LogWatch
from machincast_push.model import Document
from pigeon import Crier
from push_steps import Context, pusher, stored_parameter, window
from pytest_bdd import given, parsers, scenarios, then, when

from conftest import PLUGIN
from machincast.clock import FixedClock

scenarios(str(PLUGIN / "tests" / "features" / "incidents.feature"))

LINES = (
	"{% for incident in incidents() %}{{ incident.at | hour }} {{ incident.kind }} : {{ incident.message }}"
	"{% if not loop.last %} / {% endif %}{% endfor %}"
)
REPORT = (
	"bilan : {% for incident in incidents() %}{{ incident.at | hour }} {{ incident.level }}, {{ incident.kind }} : "
	"{{ incident.message }}{% if not loop.last %} / {% endif %}{% else %}rien à signaler{% endfor %}"
)
LEVELS = {"l'incident": "incident", "l'alerte": "warning", "l'information": "info"}


@pytest.fixture
def watches() -> list[LogWatch]:
	"""La surveillance en cours, la dernière ; aucune une fois Machin cast arrêté."""
	return []


ALERT = model.Publication(
	name="", trigger=model.INCIDENT, documents=(Document("message.txt", LINES, content_type="text/plain"),)
)


def _save(context: Context, publication: model.Publication, destinations: str) -> None:
	context.memory.save_publication(
		dataclasses.replace(publication, destinations=tuple(destinations.strip("« »").split(" » et « ")))
	)


@given(
	parsers.re(
		r"la publication « (?P<name>[^»]+) », vers (?P<destinations>.+), à chaque incident, au plus toutes les"
		r" (?P<gap>\d+) minutes"
	)
)
def incident_publication(context: Context, name: str, destinations: str, gap: str) -> None:
	_save(context, dataclasses.replace(ALERT, name=name, gap=int(gap)), destinations)


@given(
	parsers.re(
		r"la publication « (?P<name>[^»]+) », vers « (?P<destination>[^»]+) », à chaque incident, au template « (?P<template>.+) »$"
	)
)
def templated_publication(context: Context, name: str, destination: str, template: str) -> None:
	document = dataclasses.replace(ALERT.documents[0], template=template)
	_save(context, dataclasses.replace(ALERT, name=name, documents=(document,)), destination)


@given(parsers.parse("la publication désactivée « {name} », vers « {destination} », à chaque incident"))
def disabled_publication(context: Context, name: str, destination: str) -> None:
	_save(context, dataclasses.replace(ALERT, name=name, enabled=False), destination)


@given(parsers.parse("la publication « {name} », vers « {destination} », à la fin d'un incident"))
def end_publication(context: Context, name: str, destination: str) -> None:
	_save(context, dataclasses.replace(ALERT, name=name, trigger=model.INCIDENT_END), destination)


@given(
	parsers.re(
		r"la publication « (?P<name>[^»]+) », vers « (?P<destination>[^»]+) », chaque jour"
		r"(?: à l'heure de la tâche quotidienne|(?P<empty>, même sans incident))$"
	)
)
def daily_publication(context: Context, name: str, destination: str, empty: str | None) -> None:
	publication = model.Publication(
		name=name,
		trigger=model.DAILY,
		documents=(Document("message.txt", REPORT, content_type="text/plain"),),
		empty=empty is not None,
	)
	_save(context, publication, destination)


@given("Machin cast surveille le log")
@when("Machin cast est relancé, et surveille le log")
def watching(context: Context, watches: list[LogWatch]) -> None:
	watches[:] = [LogWatch(pusher(context), time(10), run=lambda job: job())]
	watches[0].step()


@when("Machin cast s'arrête")
def stopped(watches: list[LogWatch]) -> None:
	watches.clear()


@when("l'antenne est finie depuis 30 secondes")
def air_over(context: Context) -> None:
	pusher(context).close()


@given(
	parsers.re(r"(?P<level>l'incident|l'alerte|l'information) « (?P<kind>[^»]+) » est notée? : « (?P<message>.+) »$")
)
@when(parsers.re(r"(?P<level>l'incident|l'alerte|l'information) « (?P<kind>[^»]+) » est notée? : « (?P<message>.+) »$"))
def noted(context: Context, level: str, kind: str, message: str) -> None:
	context.scene.add_log(LEVELS[level], kind, message, context.clock.now())


def _pass(context: Context, watches: list[LogWatch], duration: timedelta) -> None:
	"""Le temps passe, la surveillance regardant le log à la fin."""
	assert isinstance(context.clock, FixedClock)
	context.clock.advance(duration)
	context.antenna = dataclasses.replace(context.antenna, now=context.clock.now())
	for watch in watches:
		watch.step()


@when(parsers.parse("{seconds:d} secondes passent"))
def seconds_pass(context: Context, watches: list[LogWatch], seconds: int) -> None:
	_pass(context, watches, timedelta(seconds=seconds))


@when(parsers.parse("{minutes:d} minutes passent"))
def minutes_pass(context: Context, watches: list[LogWatch], minutes: int) -> None:
	_pass(context, watches, timedelta(minutes=minutes))


@then(parsers.re(r"le crieur a crié « (?P<text>.+) »$"))
def cried_last(crier: Crier, text: str) -> None:
	assert [message.text for message in crier.cried][-1:] == [text]


def _reports(crier: Crier) -> list[str]:
	return [message.text for message in crier.cried if message.text.startswith("bilan : ")]


@then("aucun bilan n'est crié")
def no_report(crier: Crier) -> None:
	assert _reports(crier) == []


@then(parsers.parse("{count:d} bilan est crié"))
def reports(crier: Crier, count: int) -> None:
	assert len(_reports(crier)) == count, crier.cried


@then(parsers.re(r"le dernier incident du log est « (?P<kind>[^»]+) » : « (?P<message>.+) »$"))
def last_noted(context: Context, kind: str, message: str) -> None:
	assert context.scene.noted()[-1] == (kind, message)


# ─── La fenêtre ────────────────────────────────────────────


@when(parsers.parse("je règle l'intervalle sur {minutes:d} minutes"))
def sets_gap(context: Context, minutes: int) -> None:
	window(context).publications.gap.setValue(minutes)


@then(
	parsers.parse(
		"la publication « {name} » est enregistrée, à chaque incident, au plus toutes les {minutes:d} minutes"
	)
)
def gap_saved(context: Context, name: str, minutes: int) -> None:
	public = stored_parameter(context, model.PUBLICATIONS, name).public
	assert (public["trigger"], public["gap"]) == (model.INCIDENT, minutes)


@then(parsers.parse("la publication « {name} » est enregistrée, chaque jour, même sans incident"))
def empty_saved(context: Context, name: str) -> None:
	public = stored_parameter(context, model.PUBLICATIONS, name).public
	assert (public["trigger"], public["empty"]) == (model.DAILY, True)
