"""Scénarios de l'écran de simulation (https://github.com/dascritch/machincast/issues/37).

Machin player simule ici sur la base de test, par tests/sample_simulation.py : la base de production de la
configuration des tests est volontairement inexistante. Les étapes de la fenêtre, des onglets et des éléments en base
sont dans tests/interface_steps.py.
"""

import os
import sys
from collections.abc import Iterator
from datetime import datetime
from itertools import product
from pathlib import Path

import psycopg
import pytest
from PySide6.QtCore import QDate, QDateTime, QTime
from PySide6.QtWidgets import QLabel, QWidget
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot
from tests.interface_steps import NAME, Context, window

from machincast.interface import dialogs, simulation
from machincast.interface.simulation import COLUMNS, SimulationScreen

PLUGIN = Path(__file__).resolve().parents[1]

scenarios(str(PLUGIN / "tests" / "features" / "simulation_interface.feature"))

Connection = psycopg.Connection[tuple[object, ...]]
SIMULATOR = Path(__file__).resolve().parents[3] / "tests" / "simulation_fixtures.py"
SIMULATION_COMMAND = simulation.simulation_command
MAXIMAL_DURATION = 60_000
"""Millisecondes qu'une simulation a pour finir."""


@pytest.fixture
def tracking() -> dict[str, object]:
	"""Ce que les étapes notent en passant : le répertoire temporaire de l'onglet, ce que le sélecteur a proposé."""
	return {}


def shown_lines(opened: SimulationScreen) -> list[list[str]]:
	"""Les lignes que montre la table, filtres compris."""
	rows, columns = range(opened.plays.rowCount()), range(opened.plays.columnCount())
	places = product(rows, columns)
	cells = [str(opened.plays.index(row, column).data()) for row, column in places]
	return [cells[start : start + len(columns)] for start in range(0, len(cells), len(columns))]


def screen(interface: Context) -> SimulationScreen:
	tabs = window(interface).ui.tabs
	index_list = []
	for index in range(tabs.count()):
		if isinstance(widget := tabs.widget(index), SimulationScreen):
			index_list.append(widget)
	(found,) = index_list
	return found


def exports(interface: Context) -> Path:
	return interface.directory / "exports"


def rule(text: str) -> QDateTime:
	moment = datetime.fromisoformat(text)
	return QDateTime(QDate(moment.year, moment.month, moment.day), QTime(moment.hour, moment.minute))


def shows(editing: QDateTime) -> str:
	return str(editing.toString("yyyy-MM-dd HH:mm"))


def simulator(interface: Context, *options: str) -> None:
	def command(configuration: Path | None) -> list[str]:
		assert configuration is not None
		return [sys.executable, str(SIMULATOR), *options, "--config", str(configuration)]

	interface.monkeypatch.setattr(simulation, "simulation_command", command)


# ─── Étant donné ───────────────────────────────────────────


@given("un Machin player qui simule sur la base de test")
def on_test_database(interface: Context) -> None:
	simulator(interface)


@given("un Machin player qui simule sans base joignable")
def without_database(interface: Context) -> None:
	simulator(interface, "--sans-base")


@given("un Machin player qui échoue après avoir simulé")
def who_failed(interface: Context) -> None:
	simulator(interface, "--echoue")


@given("un Machin player qui attend après le premier de ses trois sonores")
def who_pauses(interface: Context, waiting_end: Path) -> None:
	simulator(interface, "--pause", str(waiting_end))


@given(parsers.parse("le sonore « {title} » est à l'état « {state} » en base"))
@when(parsers.parse("le sonore « {title} » est à l'état « {state} » en base"))
def sound_state(empty_database: Connection, title: str, state: str) -> None:
	empty_database.execute("UPDATE sounds SET state = %s WHERE title = %s", (state, title))


# ─── Quand ─────────────────────────────────────────────────


@when(parsers.parse("je règle la simulation du « {start} » au « {end} »"))
def set_(interface: Context, start: str, end: str) -> None:
	opened = screen(interface)
	opened.start.setDateTime(rule(start))
	opened.end.setDateTime(rule(end))


@when("Machin player attend avant de simuler")
def waits(interface: Context, waiting_end: Path) -> None:
	simulator(interface, "--attend", str(waiting_end))


@pytest.fixture
def waiting_end(interface: Context) -> Iterator[Path]:
	"""Le fichier qui termine l'attente du Machin player factice ; il est créé en fin de scénario."""
	end = interface.directory / "fin-de-l-attente"
	yield end
	end.touch()


@when("je lance la simulation")
def launch(interface: Context, qtbot: QtBot, tracking: dict[str, object]) -> None:
	opened = screen(interface)
	tracking["temporaire"] = opened.temporary
	opened.simulate.click()
	qtbot.waitUntil(lambda: not opened.ongoing(), timeout=MAXIMAL_DURATION)


@when("je lance la simulation, sans attendre sa fin")
def launch_without_wait(interface: Context, qtbot: QtBot, tracking: dict[str, object]) -> None:
	opened = screen(interface)
	tracking["temporaire"] = opened.temporary
	opened.simulate.click()
	process = opened.process
	assert process is not None
	qtbot.waitUntil(lambda: process.processId() > 0, timeout=MAXIMAL_DURATION)
	tracking["pid"] = process.processId()


@when("Machin player reprend, et finit la simulation")
def resumes(interface: Context, qtbot: QtBot, tracking: dict[str, object], waiting_end: Path) -> None:
	opened = screen(interface)
	percents: list[int] = []
	opened.computation.bar.valueChanged.connect(percents.append)
	waiting_end.touch()
	qtbot.waitUntil(lambda: not opened.ongoing(), timeout=MAXIMAL_DURATION)
	tracking["pourcentages"] = percents


@when(parsers.parse("j'exporte la simulation sous « {name} », avec le filtre « {filter_} »"))
def export(interface: Context, tracking: dict[str, object], name: str, filter_: str) -> None:
	exports(interface).mkdir(exist_ok=True)

	def choose(_parent: QWidget, offers: str, filters: list[str]) -> tuple[Path, str]:
		assert filter_ in filters
		tracking["propose"] = offers
		return exports(interface) / name, filter_

	interface.monkeypatch.setattr(dialogs, "choose_export", choose)
	screen(interface).export.click()


@when("j'abandonne l'export de la simulation")
def abandon(interface: Context) -> None:
	def choose(_parent: QWidget, _offered: str, _filters: list[str]) -> None:
		return None

	interface.monkeypatch.setattr(dialogs, "choose_export", choose)
	screen(interface).export.click()


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.parse("la simulation est réglée du « {start} » au « {end} »"))
def adjusted(interface: Context, start: str, end: str) -> None:
	opened = screen(interface)
	assert (shows(opened.start.dateTime()), shows(opened.end.dateTime())) == (start, end)


@then("le tableau de la simulation n'est pas grisé, et n'a pas d'encadré")
def usable_table(interface: Context) -> None:
	opened = screen(interface)
	assert (opened.table.isEnabled(), opened.computation.isHidden()) == (True, True)


@then(parsers.parse("le tableau de la simulation est grisé, sous un encadré « {text} », en son milieu"))
def covered_table(interface: Context, qtbot: QtBot, text: str) -> None:
	opened = screen(interface)
	window(interface).show()
	qtbot.waitUntil(opened.computation.isVisible)
	label = opened.computation.findChild(QLabel)
	assert isinstance(label, QLabel)
	assert (opened.table.isEnabled(), opened.computation.isEnabled(), label.text()) == (False, True, text)
	centre = opened.table.geometry().center()
	assert (opened.computation.geometry().center() - centre).manhattanLength() <= 2
	above = opened.childAt(centre)
	assert (above is opened.computation) or (opened.computation.isAncestorOf(above)), above


@then(parsers.parse("la barre de progression de l'encadré arrive à {percent:d} %"))
def progress(interface: Context, qtbot: QtBot, percent: int) -> None:
	bar = screen(interface).computation.bar
	qtbot.waitUntil(lambda: bar.value() == percent, timeout=MAXIMAL_DURATION)
	assert (bar.minimum(), bar.maximum()) == (0, 100)


@then(parsers.parse("la barre de progression de l'encadré est arrivée à {percent:d} %"))
def progressed(tracking: dict[str, object], percent: int) -> None:
	assert tracking["pourcentages"] == [66, percent]


@then("le compte de la simulation est vide")
def empty_count(interface: Context) -> None:
	assert screen(interface).count.text() == ""


@then(parsers.parse("le compte de la simulation est « {text} »"))
def count(interface: Context, text: str) -> None:
	assert screen(interface).count.text() == text


@then(parsers.parse("le compte de la simulation commence par « {start} »"))
def started_count(interface: Context, start: str) -> None:
	text = screen(interface).count.text()
	assert text.startswith(start), text


@then(parsers.re(r"le bouton « (?P<button>Simuler|Exporter…) » de la simulation est (?P<state>actif|inactif)"))
def button(interface: Context, button: str, state: str) -> None:
	opened = screen(interface)
	buttons = {"Simuler": opened.simulate, "Exporter…": opened.export}
	assert buttons[button].isEnabled() == (state == "actif")


@then("la simulation montre les passages :")
def plays(interface: Context, datatable: list[list[str]]) -> None:
	headers, *rows = datatable
	model = screen(interface).model
	column_list = []
	for column in range(model.columnCount()):
		column_list.append(str(model.horizontalHeaderItem(column).text()))
	header_list = []
	for header in headers:
		header_list.append(header.strip())
	assert column_list == header_list
	expected_list = []
	for expected_row in rows:
		value_list = []
		for value in expected_row:
			value_list.append(value.strip())
		expected_list.append(value_list)
	location = COLUMNS.index("Emplacement")
	for row in expected_list:
		row[location] = interface.path(row[location])
	assert shown_lines(screen(interface)) == expected_list


@then("la simulation montre aucun passage")
def no_play(interface: Context) -> None:
	assert shown_lines(screen(interface)) == []


@then(parsers.parse("la simulation montre les titres {titles}"))
def titles(interface: Context, titles: str) -> None:
	line_list = []
	for line in shown_lines(screen(interface)):
		line_list.append(line[3])
	assert line_list == NAME.findall(titles)


@then("la simulation ne signale rien")
def reported_nothing(interface: Context) -> None:
	anomalies = screen(interface).anomalies
	assert (anomalies.count() == 0) and (anomalies.isHidden())


@then(parsers.parse("la simulation signale « {text} »"))
def reports(interface: Context, text: str) -> None:
	anomalies = screen(interface).anomalies
	assert not anomalies.isHidden()
	row_list = []
	for row in range(anomalies.count()):
		row_list.append(anomalies.item(row).text())
	assert row_list == [text]


@then("l'airplay de la base est vide")
def empty_airplay(empty_database: Connection) -> None:
	line = empty_database.execute("SELECT count(*) FROM airplay").fetchone()
	assert line == (0,)


@then("aucune simulation n'a été lancée")
def no_launched(interface: Context) -> None:
	assert screen(interface).launched_list == 0


@then(parsers.parse("{count:d} simulations ont été lancées"))
def launched_list(interface: Context, count: int) -> None:
	assert screen(interface).launched_list == count


@then("le Machin player de la simulation est arrêté")
def stops(tracking: dict[str, object]) -> None:
	pid = tracking["pid"]
	assert isinstance(pid, int)
	with pytest.raises(ProcessLookupError):
		os.kill(pid, 0)


@then(parsers.parse("la commande de simulation pour « {path} » est Machin player --config « {expected} »"))
def command(path: str, expected: str) -> None:
	assert SIMULATION_COMMAND(Path(path)) == [sys.executable, "-m", "machincast.player", "--config", expected]
	assert SIMULATION_COMMAND(None) == [sys.executable, "-m", "machincast.player"]


@then(parsers.parse("le sélecteur d'export a proposé « {name} »"))
def offers(tracking: dict[str, object], name: str) -> None:
	assert tracking["propose"] == name


@then(parsers.parse("le fichier « {file} » exporté est la sortie {extension} de la simulation"))
def exported(interface: Context, file: str, extension: str) -> None:
	(only,) = list(exports(interface).iterdir())
	assert only.name == file
	assert only.read_bytes() == (screen(interface).temporary / f"simulation{extension}").read_bytes()


@then(parsers.parse("la barre d'état a annoncé l'export de la simulation dans « {file} »"))
def announces_export(interface: Context, file: str) -> None:
	assert f"Simulation exportée dans {exports(interface) / file}." in interface.announcements


@then("aucun fichier n'a été exporté")
def exported_nothing(interface: Context) -> None:
	assert (not exports(interface).exists()) or (not list(exports(interface).iterdir()))


@then("le répertoire temporaire de la simulation n'existe plus")
def temporary_erased(tracking: dict[str, object]) -> None:
	temporary = tracking["temporaire"]
	assert isinstance(temporary, Path)
	assert not temporary.exists()


# ─── Filtres (https://github.com/dascritch/machincast/issues/827) ───


@when(parsers.parse("je tape « {text} » dans le filtre de la simulation"))
def type_text(interface: Context, text: str) -> None:
	screen(interface).filter_.setText(text)


@when(parsers.parse("je choisis « {entry} » au clic droit sur l'emplacement de « {title} »"))
def choose_at_location(interface: Context, entry: str, title: str) -> None:
	opened = screen(interface)
	row = [line[3] for line in shown_lines(opened)].index(title)
	cell = opened.plays.index(row, 4)
	opened.table.scrollTo(cell)
	menu = opened.columns.table_menu(opened.table.visualRect(cell).center())
	(chosen,) = [action for action in menu.actions() if action.text() == entry]
	chosen.trigger()


@then(parsers.parse("le fichier exporté « {file} » cite « {title} » et la période, mais pas « {absent} »"))
def exported_choice(interface: Context, file: str, title: str, absent: str) -> None:
	text = (interface.directory / "exports" / file).read_text(encoding="utf-8-sig")
	assert (title in text, absent in text) == (True, False)
	assert (file.endswith(".pls")) or ("2026-10-21 09:0" in text)


@then("les sorties refaites pour tous les passages sont celles de Machin player")
def same_outputs(interface: Context) -> None:
	opened = screen(interface)
	assert opened.period is not None
	for extension, text in opened.plays.outputs([], opened.period).items():
		assert text.encode() == (opened.temporary / f"simulation{extension}").read_bytes(), extension
