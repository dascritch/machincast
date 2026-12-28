"""Scénarios du bandeau des connexions à distance sur la doublure de son port
(https://github.com/dascritch/machincast/issues/1159)."""

import re
from dataclasses import dataclass, field
from datetime import datetime

import pytest
from PySide6.QtWidgets import QPushButton
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.interface.remote_connections import RemoteConnections
from machincast.interface.remote_connections_repository import Pending
from tests.doubles.remote_connections import InMemoryRemoteConnections

scenarios("remote_connections.feature")

BUTTONS = {
	"d'accepter et de refuser": ["accept_remote_connection", "refuse_remote_connection"],
	"de refuser": ["refuse_remote_connection"],
}


@dataclass
class Bench:
	repository: InMemoryRemoteConnections = field(default_factory=InMemoryRemoteConnections)
	said: list[str] = field(default_factory=list)
	"""Ce que le bandeau annonce à la barre d'état."""


@pytest.fixture
def bench() -> Bench:
	return Bench()


@given(
	parsers.re(
		r"une connexion de « (?P<user>[^»]+) » en attente, (?:code « (?P<code>\d+) »|sans code),"
		r" (?P<refusal>pas )?acceptée, avec (?P<attempts>\d+) codes faux"
	)
)
def waiting(bench: Bench, user: str, code: str | None, refusal: str | None, attempts: str) -> None:
	accepted = refusal is None
	limit = datetime.fromisoformat("2026-12-28 21:30").astimezone()
	bench.repository.waiting.append(
		Pending(1, user, "Firefox/140", "10.0.0.31", code, limit, int(attempts), accepted=accepted)
	)


@when("le bandeau s'ouvre", target_fixture="banner")
def opened(bench: Bench, qtbot: QtBot) -> RemoteConnections:
	banner = RemoteConnections(bench.repository)
	qtbot.addWidget(banner)
	banner.refused.connect(bench.said.append)
	banner.refresh()
	return banner


@when("je refuse la connexion du bandeau")
def refused(banner: RemoteConnections) -> None:
	(button,) = banner.findChildren(QPushButton, "refuse_remote_connection")
	button.click()


@when("la base ne répond plus au bandeau, qui se relit")
def lost(bench: Bench, banner: RemoteConnections) -> None:
	bench.repository.error = "connexion perdue"
	banner.refresh()


@then(parsers.parse("il dit « {text} »"))
def says(banner: RemoteConnections, text: str) -> None:
	(shown,) = [re.sub("<[^>]+>", "", said) for said in banner.texts()]
	who = "regie, depuis 10.0.0.31, Firefox/140, jusqu'à 21:30. "
	assert shown.partition(who)[2] == text, shown
	assert not banner.isHidden()


@then(parsers.re(r"il propose (?P<gestures>d'accepter et de refuser|de refuser)"))
def offers(banner: RemoteConnections, gestures: str) -> None:
	assert [button.objectName() for button in banner.findChildren(QPushButton)] == BUTTONS[gestures]


@then("le bandeau est caché")
def hidden(banner: RemoteConnections) -> None:
	assert banner.isHidden()


@then(parsers.parse("il annonce « {text} »"))
def announced(bench: Bench, text: str) -> None:
	assert bench.said == [text]
