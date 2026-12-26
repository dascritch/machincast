"""Scénarios de l'arrêt de l'interface par un signal (https://github.com/dascritch/machincast/issues/1117)."""

import logging
import os
import signal
from collections.abc import Iterator
from contextlib import AbstractContextManager
from dataclasses import dataclass
from typing import Any

import pytest
from psycopg import Connection
from PySide6.QtWidgets import QDialog
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.interface import stop_signals
from tests.interface_steps import Context, open_window, window
from tests.waiting import quiet

scenarios("stop_signals.feature")

HEEDED = 100
"""Millisecondes laissées à un signal qui ne doit rien fermer."""


@dataclass
class Listening:
	"""L'interface à l'écoute, et l'effet qu'avaient les signaux avant elle."""

	heeded: AbstractContextManager[None]
	before: dict[signal.Signals, Any]
	asked: int = 0


class ModifiedCard:
	"""Une fiche modifiée, dont l'édition continue à chaque question."""

	def __init__(self, listening: Listening) -> None:
		self.listening = listening

	def can_close(self) -> bool:
		self.listening.asked += 1
		return False


@pytest.fixture
def dialog(interface: Context, qtbot: QtBot) -> Iterator[QDialog]:
	opened = QDialog(window(interface))
	opened.setModal(True)
	yield opened
	opened.close()


@given("la fenêtre de l'interface est ouverte, à l'écoute des signaux", target_fixture="listening")
def listening(
	interface: Context, empty_database: Connection, qtbot: QtBot, request: pytest.FixtureRequest
) -> Listening:
	open_window(interface, qtbot)
	before = {number: signal.getsignal(number) for number in stop_signals.SIGNALS}
	heeded = stop_signals.heeded(window(interface))
	heeded.__enter__()
	found = Listening(heeded, before)

	def restore() -> None:
		for number, handler in before.items():
			signal.signal(number, handler)
		signal.set_wakeup_fd(-1)

	request.addfinalizer(restore)
	return found


@given("une fiche modifiée, dont je continue l'édition")
def modified(interface: Context, listening: Listening, monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setattr(window(interface), "cards", lambda: [ModifiedCard(listening)])


@given("une boîte de dialogue ouverte")
def with_dialog(dialog: QDialog) -> None:
	dialog.show()


@when(parsers.re(r"l'interface reçoit (?P<name>SIG\w+)"))
def receive(qtbot: QtBot, caplog: pytest.LogCaptureFixture, name: str) -> None:
	caplog.set_level(logging.INFO)
	os.kill(os.getpid(), signal.Signals[name])
	quiet(qtbot, HEEDED, reason="un signal ferme ce qui doit rester ouvert")


@when("l'interface cesse d'écouter les signaux")
def stop_listening(listening: Listening) -> None:
	listening.heeded.__exit__(None, None, None)


@then("la fenêtre de l'interface se ferme")
def closed(interface: Context, qtbot: QtBot) -> None:
	qtbot.waitUntil(lambda: not window(interface).isVisible())


@then(parsers.re(r"la question de fermeture a été posée (?P<times>\d+) fois, et la fenêtre reste ouverte"))
def asked(interface: Context, listening: Listening, times: str) -> None:
	assert listening.asked == int(times)
	assert window(interface).isVisible()


@then("la fenêtre reste ouverte")
def still_open(interface: Context) -> None:
	assert window(interface).isVisible()


@then(parsers.parse("le log dit « {text} »"))
def logged(caplog: pytest.LogCaptureFixture, text: str) -> None:
	assert text in [record.getMessage() for record in caplog.records]


@then("SIGINT et SIGTERM ont leur effet d'avant")
def as_before(listening: Listening) -> None:
	assert {number: signal.getsignal(number) for number in stop_signals.SIGNALS} == listening.before
	assert signal.set_wakeup_fd(-1) == -1
