"""Étapes partagées des scénarios de l'interface : les filtres d'un tableau
(https://github.com/dascritch/machincast/issues/827). Le tableau est celui de l'onglet au premier plan.

Chargé comme greffon pytest par tests/conftest.py.
"""

import re
from itertools import product, starmap
from typing import Any

from PySide6.QtCore import QModelIndex
from PySide6.QtWidgets import QMenu
from pytest_bdd import parsers, then, when

from machincast.interface.columns import of_widget
from machincast.interface.pills import Pill
from machincast.interface.table_filters import TableFilters
from tests.interface_steps import Context, found_in_tab, window


def _filters(interface: Context) -> TableFilters:
	screen: Any = window(interface).ui.tabs.currentWidget()
	found: TableFilters = screen.filters
	return found


def _entries(text: str) -> list[str]:
	"""Les entrées « A », « B » : une entrée peut elle-même avoir des guillemets, « Cacher la banque « Pubs » »."""
	return [entry.removeprefix("« ").removesuffix(" »") for entry in re.split(r"(?<=»), (?=«)", text)]


def _cell(interface: Context, text: str) -> QModelIndex:
	"""La première cellule de ce texte."""
	columns = of_widget(window(interface).ui.tabs.currentWidget())
	assert columns is not None
	model = columns.view.model()
	places = product(range(model.rowCount()), range(model.columnCount()))
	return next(cell for cell in starmap(model.index, places) if cell.data() == text)


def _cell_menu(interface: Context, text: str) -> QMenu:
	columns = of_widget(window(interface).ui.tabs.currentWidget())
	assert columns is not None
	cell = _cell(interface, text)
	columns.view.scrollTo(cell)
	return columns.table_menu(columns.view.visualRect(cell).center())


def _texts(menu: QMenu) -> list[str]:
	return [action.text().replace("&&", "&") for action in menu.actions() if not action.isSeparator()]


def _choose(menu: QMenu, text: str) -> None:
	(entry,) = [action for action in menu.actions() if action.text().replace("&&", "&") == text]
	assert entry.isEnabled()
	entry.trigger()


def _pills(interface: Context) -> list[Pill]:
	return [pill for pill in _filters(interface).bar.pills if not pill.isHidden()]


def _pill(interface: Context, text: str) -> Pill:
	(found,) = [pill for pill in _pills(interface) if pill.caption.text() == text]
	return found


@then(parsers.re(r"le clic droit sur la cellule « (?P<cell>[^»]+) » du tableau propose (?P<entries>« .+ »)$"))
def cell_offers(interface: Context, cell: str, entries: str) -> None:
	assert _texts(_cell_menu(interface, cell)) == _entries(entries)


@when(parsers.re(r"je choisis « (?P<entry>.+) » au clic droit sur la cellule « (?P<cell>[^»]+) » du tableau$"))
def choose_at_cell(interface: Context, entry: str, cell: str) -> None:
	_choose(_cell_menu(interface, cell), entry)
	found_in_tab(interface)


@when(parsers.parse("je choisis « {entry} » dans l'entonnoir du tableau"))
def choose_in_funnel(interface: Context, entry: str) -> None:
	_choose(_filters(interface).menu(), entry)
	found_in_tab(interface)


@when(parsers.re(r"je choisis « (?P<entry>[^»]+) » au clic droit sur la pilule « (?P<pill>[^»]+) »$"))
def choose_at_pill(interface: Context, entry: str, pill: str) -> None:
	_choose(_filters(interface).bar.menu(_pill(interface, pill)), entry)
	found_in_tab(interface)


@when(parsers.parse("je retire du tableau le filtre « {text} »"))
def remove_filter(interface: Context, text: str) -> None:
	_pill(interface, text).remover.click()
	found_in_tab(interface)


@then(parsers.re(r"les filtres posés sur le tableau sont (?P<texts>« .+ »)$"))
def filters_shown(interface: Context, texts: str) -> None:
	assert [pill.caption.text() for pill in _pills(interface)] == _entries(texts)
	assert not _filters(interface).bar.isHidden()


@then("aucun filtre n'est posé sur le tableau")
def no_filter(interface: Context) -> None:
	"""Sans filtre, la ligne des pilules ne prend pas de place."""
	assert (_pills(interface), _filters(interface).bar.isHidden()) == ([], True)


@then(parsers.re(r"l'entonnoir du tableau propose (?P<entries>« .+ »)$"))
def funnel_offers(interface: Context, entries: str) -> None:
	assert _texts(_filters(interface).menu()) == _entries(entries)
