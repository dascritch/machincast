"""Scénarios des fenêtres du menu « Maintenance » sur la doublure de leur port
(https://github.com/dascritch/machincast/issues/1159)."""

from dataclasses import dataclass, field
from datetime import datetime

import pytest
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.interface.deleted_elements import DeletedElementsWindow
from machincast.interface.disk_space import DiskSpaceWindow
from machincast.interface.maintenance_repository import DeletedElement
from tests.doubles.maintenance import InMemoryMaintenance

scenarios("maintenance_windows.feature")


@dataclass
class Bench:
	repository: InMemoryMaintenance = field(default_factory=InMemoryMaintenance)
	asked: list[tuple[str, int]] = field(default_factory=list)
	"""Les fiches demandées."""


@pytest.fixture
def bench() -> Bench:
	return Bench()


@given("les éléments supprimés :")
def deleted(bench: Bench, datatable: list[list[str]]) -> None:
	for identifier, row in enumerate(datatable[1:], start=1):
		category, name, moment = [cell.strip() for cell in row]
		bench.repository.deleted.append(
			DeletedElement(category, identifier, name, datetime.fromisoformat(moment).astimezone())
		)


@given("une base qui ne répond pas")
@when("la base ne répond plus")
def lost(bench: Bench) -> None:
	bench.repository.error = "connexion perdue"


@when("la fenêtre « Éléments supprimés » s'ouvre", target_fixture="elements")
def open_elements(bench: Bench, qtbot: QtBot) -> DeletedElementsWindow:
	window = DeletedElementsWindow(bench.repository)
	qtbot.addWidget(window)
	window.opened.connect(lambda category, identifier: bench.asked.append((category, identifier)))
	return window


@when("la fenêtre « Espace disque » s'ouvre", target_fixture="disk")
def open_disk(bench: Bench, qtbot: QtBot) -> DiskSpaceWindow:
	window = DiskSpaceWindow(bench.repository)
	qtbot.addWidget(window)
	return window


@when("tous les éléments sont restaurés")
def restored(bench: Bench) -> None:
	bench.repository.deleted.clear()


@when("la base répond de nouveau")
def found_again(bench: Bench) -> None:
	bench.repository.error = ""


@when("la fenêtre se relit")
def reread(elements: DeletedElementsWindow) -> None:
	elements.reread()


@when(parsers.parse("je double-clique sur l'élément « {name} »"))
def open_card(elements: DeletedElementsWindow, name: str) -> None:
	for index in range(elements.table.topLevelItemCount()):
		item = elements.table.topLevelItem(index)
		if item.text(1) == name:
			elements.table.itemDoubleClicked.emit(item, 1)


def _rows(elements: DeletedElementsWindow) -> list[list[str]]:
	lines = [elements.table.headerItem()]
	for index in range(elements.table.topLevelItemCount()):
		lines.append(elements.table.topLevelItem(index))
	rows = []
	for line in lines:
		rows.append([line.text(column) for column in range(line.columnCount())])
	return rows


@then("elle montre les éléments :")
def shown(elements: DeletedElementsWindow, datatable: list[list[str]]) -> None:
	expected = []
	for row in datatable:
		expected.append([cell.strip() for cell in row])
	assert _rows(elements) == expected
	assert elements.empty.isHidden()


@then(parsers.parse("elle dit « {text} »"))
def said(elements: DeletedElementsWindow, text: str) -> None:
	assert elements.table.topLevelItemCount() == 0
	assert (elements.empty.text(), elements.empty.isHidden()) == (text, False)


@then("elle ne montre aucun élément, sans dire qu'il n'y en a pas")
def unknown(elements: DeletedElementsWindow) -> None:
	assert (elements.table.topLevelItemCount(), elements.empty.isHidden()) == (0, True)


@then(parsers.parse("la fiche demandée est celle de « {name} », du genre « {category} »"))
def asked(bench: Bench, name: str, category: str) -> None:
	(identifier,) = [element.identifier for element in bench.repository.deleted if element.name == name]
	assert bench.asked == [(category, identifier)]


@then("elle montre au moins un point de montage, et aucun répertoire")
def only_mounts(disk: DiskSpaceWindow) -> None:
	assert disk.mounts.topLevelItemCount() > 0
	assert disk.directories.topLevelItemCount() == 0
