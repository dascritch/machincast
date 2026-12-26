"""Scénarios d'une seule interface ouverte (https://github.com/dascritch/machincast/issues/1111)."""

import logging
import os
import socket
import subprocess
import sys
from collections.abc import Callable, Iterator
from concurrent.futures import Future, ThreadPoolExecutor
from contextlib import nullcontext
from dataclasses import dataclass, field
from pathlib import Path

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

import machincast.interface.__main__ as module_interface
from machincast.configuration import PROJECT_DIRECTORY
from machincast.interface import only_window
from tests.database_fixtures import CONFIGURATION_TEST

scenarios("only_window.feature")

WAITING = 5000
"""Millisecondes laissées au second lancement."""
HOLDER = """
import sys, time
from pathlib import Path
from machincast.interface import only_window
place = only_window.claim(Path(sys.argv[1]))
print("prise", flush=True)
time.sleep(60)
"""


class Window(QWidget):
	"""La fenêtre ouverte ; tokens, les jetons d'activation qu'elle avait en passant devant."""

	def __init__(self) -> None:
		super().__init__()
		self.tokens: list[str] = []

	def activateWindow(self) -> None:
		self.tokens.append(os.environ.get(only_window.TOKEN, ""))
		super().activateWindow()


@dataclass
class Launches:
	directory: Path
	window: Window
	places: list[socket.socket] = field(default_factory=list)
	second: socket.socket | None = None

	def claim(self, name: str) -> socket.socket:
		place = only_window.claim(self.directory / name)
		assert place is not None
		self.places.append(place)
		return place


@pytest.fixture
def launches(qtbot: QtBot, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Launches]:
	monkeypatch.delenv(only_window.TOKEN, raising=False)
	opened = Window()
	qtbot.addWidget(opened)
	opened.show()
	found = Launches(tmp_path, opened)
	yield found
	for place in found.places:
		place.close()


# ─── Étant donné ───────────────────────────────────────────


@given(parsers.parse("une interface ouverte avec la configuration « {name} »"))
def opened(launches: Launches, name: str) -> None:
	only_window.Recall(launches.claim(name), launches.window)


@given("sa fenêtre est réduite")
def minimised(launches: Launches) -> None:
	launches.window.showMinimized()
	assert launches.window.isMinimized()


@given(parsers.parse("le lien « {link} » vers « {name} »"))
def linked(launches: Launches, link: str, name: str) -> None:
	(launches.directory / name).touch()
	(launches.directory / link).symlink_to(launches.directory / name)


@given(parsers.parse("l'interface de la configuration « {name} » est encore en train de s'ouvrir"))
def opening(launches: Launches, name: str) -> None:
	launches.claim(name)


@given(parsers.parse("l'interface de la configuration « {name} » ne répond plus"))
def frozen(launches: Launches, monkeypatch: pytest.MonkeyPatch, name: str) -> None:
	monkeypatch.setattr(only_window, "PATIENCE", 0.2)
	launches.claim(name)


@given(parsers.parse("une interface de la configuration « {name} », dans un autre processus, est tuée"))
def killed(launches: Launches, name: str) -> None:
	command = [sys.executable, "-c", HOLDER, str(launches.directory / name)]
	with subprocess.Popen(command, stdout=subprocess.PIPE, text=True, cwd=PROJECT_DIRECTORY) as process:
		assert process.stdout is not None
		assert process.stdout.readline() == "prise\n"
		process.kill()


@given("une interface ouverte avec la configuration de Machin interface")
def opened_for_real(launches: Launches) -> None:
	place = only_window.claim(CONFIGURATION_TEST)
	assert place is not None
	launches.places.append(place)
	only_window.Recall(place, launches.window)


# ─── Quand ─────────────────────────────────────────────────


def _relaunch(qtbot: QtBot, launches: Launches, name: str, meanwhile: Callable[[], object] = lambda: None) -> None:
	with ThreadPoolExecutor(1) as thread:
		future: Future[socket.socket | None] = thread.submit(only_window.claim, launches.directory / name)
		meanwhile()
		qtbot.waitUntil(future.done, timeout=WAITING)
	launches.second = future.result()
	if launches.second is not None:
		launches.places.append(launches.second)


@when(parsers.re(r"je relance l'interface avec la configuration « (?P<name>[^»]+) »$"))
def relaunch(qtbot: QtBot, launches: Launches, name: str, caplog: pytest.LogCaptureFixture) -> None:
	caplog.set_level(logging.INFO)
	_relaunch(qtbot, launches, name)


@when(parsers.parse("je relance l'interface avec la configuration « {name} », et le jeton d'activation « {token} »"))
def relaunch_with_token(
	qtbot: QtBot, launches: Launches, monkeypatch: pytest.MonkeyPatch, name: str, token: str
) -> None:
	monkeypatch.setenv(only_window.TOKEN, token)
	_relaunch(qtbot, launches, name, lambda: None)


@when(parsers.parse("je relance l'interface avec la configuration « {name} », et la première finit de s'ouvrir"))
def relaunch_while_opening(qtbot: QtBot, launches: Launches, name: str) -> None:
	def finish() -> None:
		qtbot.wait(300)
		only_window.Recall(launches.places[-1], launches.window)

	_relaunch(qtbot, launches, name, finish)


@when("Machin interface démarre", target_fixture="code")
def start(qtbot: QtBot, launches: Launches, monkeypatch: pytest.MonkeyPatch) -> int:
	monkeypatch.setattr(module_interface, "open_connection", lambda *_arguments: nullcontext())
	with ThreadPoolExecutor(1) as thread:
		future = thread.submit(module_interface.main, ["--config", str(CONFIGURATION_TEST)])
		qtbot.waitUntil(future.done, timeout=WAITING)
	return future.result()


# ─── Alors ─────────────────────────────────────────────────


@then("le second lancement n'ouvre pas de fenêtre")
def no_window(launches: Launches) -> None:
	assert launches.second is None


@then("le second lancement ouvre une fenêtre")
def another_window(launches: Launches) -> None:
	assert launches.second is not None


@then("la fenêtre ouverte n'est plus réduite, et passe au premier plan")
def in_front(launches: Launches) -> None:
	assert not launches.window.windowState() & Qt.WindowState.WindowMinimized
	assert launches.window.isVisible()
	assert len(launches.window.tokens) == 1


@then(parsers.parse("la fenêtre ouverte est passée au premier plan avec le jeton « {token} »"))
def in_front_with(launches: Launches, token: str) -> None:
	assert launches.window.tokens == [token]


@then("ce jeton ne reste pas dans l'environnement de l'interface")
def token_forgotten() -> None:
	assert only_window.TOKEN not in os.environ


@then(parsers.parse("le log du second lancement dit « {text} »"))
def logged(caplog: pytest.LogCaptureFixture, text: str) -> None:
	assert text in [record.getMessage() for record in caplog.records]


@then("Machin interface se termine avec le code 0, sans ouvrir de fenêtre")
def ended(launches: Launches, code: int) -> None:
	assert code == 0
	assert len(launches.window.tokens) == 1
