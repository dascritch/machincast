"""Scénarios de ce que la fenêtre garantit, sur les doublures de ses ports
(https://github.com/dascritch/machincast/issues/1159)."""

import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from machincast.configuration import AudioInput
from machincast.interface.background_programming import guarantee
from machincast.interface.input_feeds import synchronise
from machincast.interface.next_broadcast import Broadcast, refusal
from machincast.interface.sessions import Session
from machincast.shared.grid import NEVER, Event, Priority
from tests.doubles.background import InMemoryBackground
from tests.doubles.input_feeds import InMemoryInputFeeds
from tests.interface_steps import NAME

scenarios("window_ports.feature")

NOW = datetime(2026, 12, 29, 14)
"""En heure murale."""
HOUR = timedelta(hours=1)
INPUTS = re.compile("« ([^»]+) » sur « ([^»]+) »")


@dataclass
class Bench:
	background: InMemoryBackground = field(default_factory=InMemoryBackground)
	feeds: InMemoryInputFeeds = field(default_factory=InMemoryInputFeeds)
	created: str | None = None
	said: list[str] = field(default_factory=list)
	reason: str = ""


@pytest.fixture
def bench() -> Bench:
	return Bench()


def _broadcast(start: datetime, *, permanent: bool = False) -> Broadcast:
	event = Event(1, "Matinale", Priority.SHOW, start.astimezone(), None, frozenset(), NEVER)
	if permanent:
		event = Event(1, "Continue", Priority.BACKGROUND_PROGRAMMING, None, None, frozenset(), NEVER)
	return Broadcast(start, Session(event, start, None))


BROADCASTS = {
	"une émission dans une heure": _broadcast(NOW + HOUR),
	"une émission commencée": _broadcast(NOW - HOUR),
	"un fil musical permanent": _broadcast(NOW - HOUR, permanent=True),
	"un événement sans prochaine diffusion": None,
}


# ─── Étant donné ───────────────────────────────────────────


@given(parsers.re(r"en mémoire, les événements (?P<names>«.+»)$"))
def events(bench: Bench, names: str) -> None:
	bench.background.names = NAME.findall(names)


@given(parsers.parse("en mémoire, le fil musical « {name} »"))
def background(bench: Bench, name: str) -> None:
	bench.background.insert(name, "")


@given(parsers.parse("en mémoire, le feed « {name} » de l'entrée « {device} »"))
def input_feed(bench: Bench, name: str, device: str) -> None:
	bench.feeds.insert(name, device)


@given(parsers.parse("en mémoire, le feed « {name} » à une adresse"))
def address_feed(bench: Bench, name: str) -> None:
	bench.feeds.names[1] = name


# ─── Quand ─────────────────────────────────────────────────


@when("je garantis en mémoire un fil musical")
def guaranteed(bench: Bench) -> None:
	bench.created = guarantee(bench.background)


@when(parsers.re(r"j'enregistre en mémoire les entrées (?P<inputs>«.+)"))
def saved_inputs(bench: Bench, inputs: str) -> None:
	bench.said = synchronise(bench.feeds, [AudioInput(device, name) for name, device in INPUTS.findall(inputs)])


@when(parsers.re(r"on demande à décaler (?P<broadcast>une? .+)"))
def moved(bench: Bench, broadcast: str) -> None:
	bench.reason = refusal(BROADCASTS[broadcast], NOW.astimezone())


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.parse("le fil musical « {name} » est créé en mémoire"))
def created(bench: Bench, name: str) -> None:
	assert (bench.created, bench.background.backgrounds) == (name, {name: "Background programming"})


@then("aucun fil musical n'est créé en mémoire")
def not_created(bench: Bench) -> None:
	assert (bench.created, len(bench.background.backgrounds)) == (None, 1)


@then(parsers.re(r"les feeds en mémoire sont (?P<names>«.+»)$"))
def feeds(bench: Bench, names: str) -> None:
	assert list(bench.feeds.names.values()) == NAME.findall(names)


@then("rien n'est dit des entrées")
def nothing_said(bench: Bench) -> None:
	assert bench.said == []


@then(parsers.parse("il est dit deux fois « {text} »"))
def said_twice(bench: Bench, text: str) -> None:
	assert bench.said == [text, text]


@then(parsers.re(r"la raison du refus est « ?(?P<reason>.*?) »$"))
def refused(bench: Bench, reason: str) -> None:
	assert bench.reason == reason
