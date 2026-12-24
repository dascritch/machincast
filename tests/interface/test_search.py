"""Scénarios de la recherche globale (https://github.com/dascritch/machincast/issues/27,
https://github.com/dascritch/machincast/issues/105).

Les étapes de la fenêtre, des onglets et des éléments en base sont dans tests/interface_steps.py.
"""

import threading
from functools import partial

import psycopg
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QCompleter, QTableView
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.database import Role, open_connection
from machincast.interface import columns
from machincast.interface.search import SearchScreen
from machincast.interface.search_repository import After, Criteria, FoundPage
from machincast.interface.tab_manager import ACTIVE_TAB_KEY, TAB_KEY
from machincast.shared.result import Result
from tests.database_fixtures import sample_database_parameters
from tests.interface_steps import NAME, Context, found_in_tab, window
from tests.list_steps import click_title
from tests.waiting import settle

scenarios("search.feature")

Connection = psycopg.Connection[tuple[object, ...]]


def screen(interface: Context) -> SearchScreen:
	"""La recherche de l'onglet ouvert, sinon la seule ouverte (https://github.com/dascritch/machincast/issues/502)."""
	tabs = window(interface).ui.tabs
	if isinstance(current := tabs.currentWidget(), SearchScreen):
		return current
	index_list = []
	for index in range(tabs.count()):
		if isinstance(widget := tabs.widget(index), SearchScreen):
			index_list.append(widget)
	(found,) = index_list
	return found


def lines(interface: Context) -> list[list[str]]:
	model = results_table(interface).model()
	lines = []
	for row in range(model.rowCount()):
		column_list = []
		for column in range(model.columnCount()):
			column_list.append(str((model.index(row, column).data()) or ("")))
		lines.append(column_list)
	return lines


def results_table(interface: Context) -> QTableView:
	"""La table des résultats, une fois la recherche finie."""
	found_in_tab(interface)
	return screen(interface).table


def result_row(interface: Context, name: str) -> int:
	line_list = []
	for rank, line in enumerate(lines(interface)):
		if line[1] == name:
			line_list.append(rank)
	(row,) = line_list
	return row


# ─── Étant donné ───────────────────────────────────────────


@given(parsers.parse("{count:d} sonores titrés « {first} » à « {last} »"))
def numbered_sounds(empty_database: Connection, count: int, first: str, last: str) -> None:
	prefix = first.rsplit(" ", 1)[0]
	assert last == f"{prefix} {count:02d}"
	empty_database.execute(
		"INSERT INTO sounds (type, location, title, state)"
		" SELECT 'file', '/srv/spots/' || n || '.flac', %s || ' ' || CASE WHEN n < 10 THEN '0' || n ELSE n::text END,"
		" 'active'"
		" FROM generate_series(1, %s) n",
		(prefix, count),
	)


# ─── Quand ─────────────────────────────────────────────────


@when("je descends au bas de la table des résultats")
def results_to_bottom(interface: Context, qtbot: QtBot) -> None:
	"""La table lit la page suivante en arrivant au bas de ses lignes (https://github.com/dascritch/machincast/issues/857)."""
	bar = results_table(interface).verticalScrollBar()
	settle(qtbot)
	bar.setValue(bar.maximum())
	settle(qtbot)


@when(parsers.parse("je tape « {text} » dans le champ de recherche"))
def type_(interface: Context, text: str) -> None:
	screen(interface).field.setText(text)
	found_in_tab(interface)


@when(parsers.parse("j'ouvre le résultat « {name} »"))
def open_result(interface: Context, name: str) -> None:
	table = results_table(interface)
	table.activated.emit(table.model().index(result_row(interface, name), 0))


@when(parsers.parse("je choisis le résultat « {name} »"))
def choose_result(interface: Context, name: str) -> None:
	results_table(interface).selectRow(result_row(interface, name))


@when(parsers.parse("je clique sur le titre « {title} » des résultats"))
def sort_results(interface: Context, qtbot: QtBot, title: str) -> None:
	click_title(qtbot, results_table(interface), title)
	found_in_tab(interface)


@when("la base accepte de nouveau les recherches")
def accept_searches(interface: Context) -> None:
	socket, database = sample_database_parameters()
	connect = partial(open_connection, socket, database, Role.INTERFACE)
	interface.monkeypatch.setattr(window(interface).searches, "connect", connect)


@when(parsers.parse("la banque « {name} » est ajoutée en base"))
def added_bank(empty_database: Connection, name: str) -> None:
	empty_database.execute("INSERT INTO banks (internal_name, mode) VALUES (%s, 'random')", (name,))


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.parse("la table des résultats a {count:d} lignes"))
def result_lines(interface: Context, count: int) -> None:
	assert len(lines(interface)) == count


@then(parsers.parse("la table des résultats a {count:d} lignes, sans doublon"))
def result_lines_without_duplicates(interface: Context, count: int) -> None:
	names = []
	for line in lines(interface):
		names.append(line[1])
	assert (len(names), len(set(names))) == (count, count)


@then("la table des résultats montre sa première ligne")
def shown_beginning(interface: Context, qtbot: QtBot) -> None:
	table = results_table(interface)
	settle(qtbot, lambda: table.rowAt(0) == 0)


@then(parsers.parse("le premier résultat est « {name} »"))
def first_result(interface: Context, name: str) -> None:
	assert lines(interface)[0][1] == name


@then(parsers.parse("le résultat choisi est « {name} »"))
def chosen_result(interface: Context, name: str) -> None:
	rows = results_table(interface).selectionModel().selectedRows()
	assert [index.row() for index in rows] == [result_row(interface, name)]


@then(parsers.parse("les résultats exportés sont {count:d}, de « {first} » à « {last} »"))
def exported_results(interface: Context, count: int, first: str, last: str) -> None:
	results_table(interface)
	_titles, *rows = screen(interface).columns.in_csv().splitlines()
	names = [row.split(";")[1] for row in rows]
	assert (len(names), names[0], names[-1]) == (count, first, last)


@then("le champ de recherche a le focus")
def has_focus(interface: Context) -> None:
	assert window(interface).focusWidget() is screen(interface).field


@then(parsers.parse("le champ de recherche a le focus, avec « {text} » sélectionné"))
def has_focus_and_selected(interface: Context, text: str) -> None:
	assert window(interface).focusWidget() is screen(interface).field
	assert screen(interface).field.selectedText() == text


@then(parsers.parse("le champ de recherche contient « {text} »"))
def contains(interface: Context, text: str) -> None:
	assert screen(interface).field.text() == text


@when("je compte les recherches dans la base", target_fixture="searches")
def count_searches(interface: Context) -> list[Criteria]:
	searches: list[Criteria] = []
	repository = window(interface).searches
	original = repository.page

	def counted(
		criteria: Criteria, limit: int | None, after: After | None, stop: threading.Event
	) -> Result[FoundPage, str]:
		searches.append(criteria)
		return original(criteria, limit, after, stop)

	interface.monkeypatch.setattr(repository, "page", counted)
	return searches


@then(parsers.parse("la base a été interrogée par {count:d} recherche"))
def counted_searches(searches: list[Criteria], count: int) -> None:
	assert len(searches) == count


@then("le champ de recherche ne propose pas de suggestions")
def without_suggestions(interface: Context) -> None:
	opened = screen(interface)
	assert opened.field.completer() is None
	assert opened.findChildren(QCompleter) == []


@then(parsers.re(r"les résultats nommés sont (?P<names>aucun|«.+)"))
def result_names(interface: Context, names: str) -> None:
	line_list = []
	for line in lines(interface):
		line_list.append(line[1])
	assert line_list == NAME.findall(names)


@then("les résultats sont :")
def results(interface: Context, datatable: list[list[str]]) -> None:
	headers, *rows = datatable
	model = results_table(interface).model()
	titles = []
	for column in range(model.columnCount()):
		titles.append(str(model.headerData(column, Qt.Orientation.Horizontal)))
	header_list = []
	for header in headers:
		header_list.append(header.strip())
	assert titles == header_list
	values_list = []
	for values in rows:
		value_list = []
		for value in values:
			value_list.append(value.strip())
		values_list.append(value_list)
	assert lines(interface) == values_list


@then(parsers.parse("le compte des résultats est « {text} »"))
def count(interface: Context, text: str) -> None:
	results_table(interface)
	assert screen(interface).count.text() == text


@then(parsers.parse("le compte des résultats devient « {text} »"))
def future_count(interface: Context, qtbot: QtBot, text: str) -> None:
	settle(qtbot, lambda: screen(interface).count.text() == text)


@then(parsers.parse("le compte des résultats commence par « {text} »"))
def beginning_of_count(interface: Context, text: str) -> None:
	results_table(interface)
	assert screen(interface).count.text().startswith(text), screen(interface).count.text()


@given(parsers.re(r"les onglets retenus (?P<keys>«.+)"))
def retained_tabs(keys: str) -> None:
	"""Les clés d'onglets retenues à la dernière fermeture, l'onglet Antenne actif."""
	settings = columns.settings()
	settings.setValue(TAB_KEY, NAME.findall(keys))
	settings.setValue(ACTIVE_TAB_KEY, "on_air")
