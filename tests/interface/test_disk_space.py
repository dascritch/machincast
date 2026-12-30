"""Scénarios de la fenêtre « Espace disque » (https://github.com/dascritch/machincast/issues/533).

Les répertoires des banques sont dans le répertoire du scénario ; le compte du service n'existe pas : c'est le compte
des tests qui lit, comme Machin player lancé à la main.
"""

import shutil
from pathlib import Path
from typing import NamedTuple

import pytest
from PySide6.QtWidgets import QTreeWidgetItem
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast import access
from machincast.interface import display, preferences
from machincast.interface.disk_space import DIRECTORY, USED, DiskSpaceWindow, mount_point
from machincast.interface.waveform_cache import WaveformCache, default_directory
from tests.interface_steps import Context, window

scenarios("disk_space.feature")


@pytest.fixture(autouse=True)
def without_service(monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setattr(access, "service_account", lambda name=None: None)


class Disk(NamedTuple):
	total: int
	used: int
	free: int


MEGABYTE = 1024 * 1024


@given(parsers.parse("un disque de {total:d} Mo dont {free:d} Mo sont libres"))
def small_disk(monkeypatch: pytest.MonkeyPatch, total: int, free: int) -> None:
	"""https://github.com/dascritch/machincast/issues/947 : tous les points de montage, ceux du scénario compris."""
	disk = Disk(total * MEGABYTE, (total - free) * MEGABYTE, free * MEGABYTE)
	monkeypatch.setattr(shutil, "disk_usage", lambda _path: disk)


@when(parsers.parse("le cache des formes d'onde est plafonné à {megabytes:d} Mo"))
def capped_cache(megabytes: int) -> None:
	preferences.define_waveform_cache(megabytes)


@when("le répertoire du cache des formes d'onde ne peut pas s'écrire")
def unwritable_cache(monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setattr(WaveformCache, "writable", lambda _self: False)


def _cache_line(interface: Context) -> QTreeWidgetItem:
	table = _opened(interface).mounts
	found = []
	for rank in range(table.topLevelItemCount()):
		line = table.topLevelItem(rank)
		assert line is not None
		if line.text(0).startswith("Cache des formes d'onde : "):
			found.append(line)
	assert len(found) == 1
	return found[0]


@then(
	"la ligne du cache des formes d'onde montre son répertoire, l'espace libre et la taille de son point de montage,"
	" sans rien d'autre"
)
def cache_line(interface: Context) -> None:
	line = _cache_line(interface)
	assert line.text(0) == f"Cache des formes d'onde : {default_directory()}"
	usage = shutil.disk_usage(mount_point(default_directory().parent))
	assert line.text(1) == display.size(usage.free)
	assert line.text(2) == display.size(usage.total)


@then(parsers.parse("la ligne du cache des formes d'onde dit « {note} », avec {free:d} Mo libres sur {total:d} Mo"))
def cache_line_short(interface: Context, note: str, free: int, total: int) -> None:
	line = _cache_line(interface)
	assert line.text(0) == f"Cache des formes d'onde : {default_directory()} — {note}"
	assert line.text(1) == display.size(free * MEGABYTE)
	assert line.text(2) == display.size(total * MEGABYTE)


@then(parsers.parse("la ligne du cache des formes d'onde dit « {note} »"))
def cache_line_note(interface: Context, note: str) -> None:
	assert _cache_line(interface).text(0) == f"Cache des formes d'onde : {default_directory()} — {note}"


@given(parsers.re(r"le répertoire « (?P<directory>[^»]+) » contient des fichiers de (?P<sizes>[\d et]+) octets"))
def files(interface: Context, directory: str, sizes: str) -> None:
	folder = Path(interface.path(directory))
	folder.mkdir(parents=True, exist_ok=True)
	for rank, size in enumerate(sizes.split(" et ")):
		(folder / f"fichier-{rank}.bin").write_bytes(b"0" * int(size))


def _opened(interface: Context) -> DiskSpaceWindow:
	opened = window(interface).disk_space
	assert opened is not None
	return opened


def _lines(interface: Context) -> list[QTreeWidgetItem]:
	table = _opened(interface).directories
	found = []
	for rank in range(table.topLevelItemCount()):
		line = table.topLevelItem(rank)
		assert line is not None
		found.append(line)
	return found


@then("la fenêtre « Espace disque » montre bientôt les répertoires :")
def shown_directories(interface: Context, qtbot: QtBot, datatable: list[list[str]]) -> None:
	_header, *rows = datatable
	expected = []
	for directory, bank, used in rows:
		expected.append([interface.path(directory.strip()), bank.strip(), used.strip()])

	def counted() -> bool:
		done = True
		for line in _lines(interface):
			if line.text(USED) == "comptage…":
				done = False
		return done

	qtbot.waitUntil(counted, timeout=5000)
	shown = []
	for line in _lines(interface):
		shown.append([line.text(DIRECTORY), line.text(1), line.text(USED)])
	assert shown == expected


@then("chaque répertoire qui existe a l'espace libre de son point de montage")
def free_spaces(interface: Context) -> None:
	for line in _lines(interface):
		if Path(line.text(DIRECTORY)).exists():
			assert line.text(3).endswith(("o", "ko", "Mo", "Go", "To")), line.text(3)


@then(
	"la fenêtre « Espace disque » montre le point de montage du répertoire du scénario, une seule fois, avec son espace"
	" libre et sa taille"
)
def shown_mount(interface: Context) -> None:
	table = _opened(interface).mounts
	expected = str(mount_point(Path(interface.path("…/musique"))))
	found = []
	for rank in range(table.topLevelItemCount()):
		line = table.topLevelItem(rank)
		assert line is not None
		if line.text(0) == expected:
			found.append(line)
	assert len(found) == 1, expected
	assert found[0].text(2) == display.size(shutil.disk_usage(expected).total)
	assert found[0].text(1) != ""


@when(parsers.parse("je double-clique sur le répertoire « {directory} » de la fenêtre « Espace disque »"))
def double_click(interface: Context, directory: str) -> None:
	for line in _lines(interface):
		if line.text(DIRECTORY) == interface.path(directory):
			_opened(interface).directories.itemDoubleClicked.emit(line, DIRECTORY)
			return
	raise AssertionError(directory)
