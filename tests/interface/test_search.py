"""Scénarios de la recherche globale (https://github.com/dascritch/machincast/issues/27,
https://github.com/dascritch/machincast/issues/105).

Les étapes de la fenêtre, des onglets et des éléments en base sont dans tests/interface_steps.py.
"""

import psycopg
import pytest
from psycopg.rows import TupleRow
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QCompleter
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.interface import columns
from machincast.interface.queries import search as queries
from machincast.interface.search import SearchScreen
from machincast.interface.tab_manager import ACTIVE_TAB_KEY, TAB_KEY
from tests.interface_steps import NAME, Context, window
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
	model = screen(interface).model
	lines = []
	for row in range(model.rowCount()):
		column_list = []
		for column in range(model.columnCount()):
			column_list.append(str((model.index(row, column).data()) or ("")))
		lines.append(column_list)
	return lines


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
	settle(qtbot)
	bar = screen(interface).table.verticalScrollBar()
	bar.setValue(bar.maximum())
	settle(qtbot)


@when(parsers.parse("je tape « {text} » dans le champ de recherche"))
def type_(interface: Context, text: str) -> None:
	screen(interface).field.setText(text)


@when(parsers.parse("j'ouvre le résultat « {name} »"))
def open_result(interface: Context, name: str) -> None:
	opened = screen(interface)
	line_list = []
	for rank, line in enumerate(lines(interface)):
		if line[1] == name:
			line_list.append(rank)
	(row,) = line_list
	opened.table.activated.emit(opened.model.index(row, 0))


@when(parsers.parse("la banque « {name} » est ajoutée en base"))
def added_bank(empty_database: Connection, name: str) -> None:
	empty_database.execute("INSERT INTO banks (internal_name, mode) VALUES (%s, 'random')", (name,))


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.parse("la table des résultats a {count:d} lignes"))
def result_lines(interface: Context, count: int) -> None:
	assert screen(interface).model.rowCount() == count


@then(parsers.parse("la table des résultats a {count:d} lignes, sans doublon"))
def result_lines_without_duplicates(interface: Context, count: int) -> None:
	names = []
	for line in lines(interface):
		names.append(line[1])
	assert (len(names), len(set(names))) == (count, count)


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
def count_searches(monkeypatch: pytest.MonkeyPatch) -> list[str]:
	searches: list[str] = []
	original = queries.found

	def counted(connection: queries.Connection, pattern: str, limit: int, offset: int) -> list[TupleRow]:
		searches.append(pattern)
		return original(connection, pattern, limit, offset)

	monkeypatch.setattr(queries, "found", counted)
	return searches


@then(parsers.parse("la base a été interrogée par {count:d} recherche"))
def counted_searches(searches: list[str], count: int) -> None:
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
	model = screen(interface).model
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
	assert screen(interface).count.text() == text


@given(parsers.re(r"les onglets retenus (?P<keys>«.+)"))
def retained_tabs(keys: str) -> None:
	"""Les clés d'onglets retenues à la dernière fermeture, l'onglet Antenne actif."""
	settings = columns.settings()
	settings.setValue(TAB_KEY, NAME.findall(keys))
	settings.setValue(ACTIVE_TAB_KEY, "on_air")
