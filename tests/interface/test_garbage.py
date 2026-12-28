"""Scénarios du ramasse-miettes, dans le seul fil de l'interface
(https://github.com/dascritch/machincast/issues/1140)."""

import gc
import subprocess
import sys
import threading
import weakref
from collections.abc import Iterator
from dataclasses import dataclass, field

import pytest
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QDialog
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.interface import garbage

scenarios("garbage.feature")

SCREENS = 20


class Screen(QDialog):
	"""Un écran qui se retient lui-même, comme une fiche : seul le ramasse-miettes l'efface."""

	def __init__(self) -> None:
		super().__init__()
		self.itself = self
		QTimer(self).start(1000)


@dataclass
class Collections:
	"""Les fils des ramassages, et les écrans fermés."""

	threads: list[threading.Thread] = field(default_factory=list)
	screens: list[weakref.ref[Screen]] = field(default_factory=list)

	def note(self, phase: str, _information: dict[str, int]) -> None:
		if phase == "start":
			self.threads.append(threading.current_thread())


@pytest.fixture
def collections() -> Iterator[Collections]:
	noted = Collections()
	gc.collect()
	gc.callbacks.append(noted.note)
	yield noted
	gc.callbacks.remove(noted.note)
	gc.unfreeze()
	gc.enable()


@given("l'interface, qui ramasse ses objets dans son fil", target_fixture="interface_window")
def collecting(collections: Collections, qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> QDialog:
	monkeypatch.setattr(garbage, "PERIOD", 20)
	parent = QDialog()
	qtbot.addWidget(parent)
	garbage.collect_here(parent)
	return parent


@given("un écran fermé, avec son minuteur")
def closed(collections: Collections) -> None:
	for _number in range(SCREENS):
		collections.screens.append(weakref.ref(Screen()))


@when(parsers.parse("un autre fil crée {number:d} objets"))
def working(number: int) -> None:
	thread = threading.Thread(target=lambda: [[index] for index in range(number)])
	thread.start()
	thread.join()


@then("aucun ramassage n'a eu lieu dans un autre fil")
def none_elsewhere(collections: Collections) -> None:
	assert set(collections.threads) <= {threading.main_thread()}
	assert all(screen() is not None for screen in collections.screens)


@then("l'écran fermé s'efface dans le fil de l'interface")
def erased(collections: Collections, qtbot: QtBot) -> None:
	qtbot.waitUntil(lambda: all(screen() is None for screen in collections.screens))
	assert set(collections.threads) == {threading.main_thread()}


@when("un programme crée l'application de l'interface", target_fixture="automatic")
def launched() -> str:
	program = "import gc\nfrom machincast.interface.application import application\napplication('essai')\nprint(gc.isenabled())"
	return subprocess.run(
		[sys.executable, "-c", program], capture_output=True, text=True, check=True, timeout=60
	).stdout


@then("le ramassage automatique y est coupé")
def disabled(automatic: str) -> None:
	assert automatic.split() == ["False"]
