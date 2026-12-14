"""Scénarios de la priorité de Machin player sur les tâches de fond (https://github.com/dascritch/machincast/issues/514).

Machin indexer est lancé dans un processus à part, sous nice, son lancement remplacé par la lecture de sa priorité :
rien n'est indexé.
"""

import os
import subprocess
import sys

import pytest
from pytest_bdd import parsers, scenarios, then, when

from machincast import priority
from machincast.indexer import __main__ as indexer

scenarios("priority.feature")

CLASSES = {"idle": priority.IOPRIO_CLASS_IDLE}
PROBE = """
import os, sys
from machincast import priority
from machincast.indexer import __main__ as indexer

def read(*_arguments, **_options):
	print(os.getpriority(os.PRIO_PROCESS, 0), priority.io_class())
	return 0

indexer.launch = read
sys.argv = ["Machin_indexer"]
raise SystemExit(indexer.main())
"""


@when(parsers.parse("Machin indexer est lancé en commande, d'une gentillesse de {nice:d}"), target_fixture="read")
def launched(nice: int) -> tuple[int, int | None]:
	command = subprocess.run(
		["nice", "-n", str(nice), sys.executable, "-c", PROBE], capture_output=True, text=True, check=True
	)
	found_nice, found_class = command.stdout.split()
	read_class = None
	if found_class != "None":
		read_class = int(found_class)
	return int(found_nice), read_class


@then(
	parsers.parse("Machin indexer tourne d'une gentillesse de {nice:d}, ses entrées-sorties en classe « {io_class} »")
)
def runs_at(read: tuple[int, int | None], nice: int, io_class: str) -> None:
	assert read == (nice, CLASSES[io_class]), read


@when("Machin indexer est appelé depuis Python avec ses arguments", target_fixture="before")
def called(monkeypatch: pytest.MonkeyPatch) -> tuple[int, int | None]:
	before = (os.getpriority(os.PRIO_PROCESS, 0), priority.io_class())
	monkeypatch.setattr(indexer, "launch", lambda *_arguments, **_options: 0)
	assert indexer.main(["--full-audit"]) == 0
	return before


@then("le processus garde sa gentillesse et sa classe d'entrées-sorties")
def unchanged(before: tuple[int, int | None]) -> None:
	assert (os.getpriority(os.PRIO_PROCESS, 0), priority.io_class()) == before
