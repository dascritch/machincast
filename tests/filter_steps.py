"""Étapes partagées des scénarios de l'interface : les filtres d'un tableau
(https://github.com/dascritch/machincast/issues/827). Le tableau est celui de l'onglet au premier plan.

Chargé comme greffon pytest par tests/conftest.py.
"""

import re
from datetime import datetime
from itertools import product, starmap
from typing import Any

import psycopg
from psycopg.rows import TupleRow
from PySide6.QtCore import QDate, QModelIndex, Qt
from PySide6.QtWidgets import QComboBox, QDateEdit, QDialogButtonBox, QMenu, QSpinBox, QWidget
from pytest_bdd import given, parsers, then, when

from machincast.interface import dialogs
from machincast.interface.columns import of_widget
from machincast.interface.filters import Filter
from machincast.interface.pills import Pill
from machincast.interface.saved_views_postgres import PostgresSavedViews
from machincast.interface.saved_views_repository import SavedView
from machincast.interface.sound_criteria import CriterionDialog
from machincast.interface.table_filters import TableFilters
from tests.interface_steps import Context, found_in_tab, window

Connection = psycopg.Connection[TupleRow]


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


@given(parsers.parse("« {title} » est créé le « {instant} » et diffusé {count:d} fois"))
def old_sound(empty_database: Connection, title: str, instant: str, count: int) -> None:
	empty_database.execute(
		"UPDATE sounds SET created_at = %s, plays = %s WHERE title = %s",
		(datetime.fromisoformat(instant).astimezone(), count, title),
	)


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


# ─── La fenêtre d'un critère ───────────────────────────────


def _criterion(interface: Context) -> CriterionDialog:
	(found,) = [dialog for dialog in _filters(interface).field.findChildren(CriterionDialog) if dialog.isVisible()]
	return found


def _fill(field: QWidget, text: str) -> None:
	"""Un nombre, un jour, ou l'un des choix."""
	if isinstance(field, QSpinBox):
		field.setValue(int(text))
	if isinstance(field, QDateEdit):
		field.setDate(QDate.fromString(text, Qt.DateFormat.ISODate))
	if isinstance(field, QComboBox):
		field.setCurrentText(text)


@then(parsers.re(r"la fenêtre du critère dit « (?P<sentence>[^»]+) », et propose (?P<buttons>« .+ »)$"))
def criterion_says(interface: Context, sentence: str, buttons: str) -> None:
	dialog = _criterion(interface)
	parts = [
		dialog.keeps.currentText(),
		dialog.criterion.before,
		dialog.operator.currentText(),
		dialog.field.property("text"),
		dialog.criterion.after,
	]
	assert " ".join(filter(None, parts)) == sentence
	assert [button.text() for button in dialog.findChildren(QDialogButtonBox)[0].buttons()] == _entries(buttons)


@when(parsers.re(r"je règle le critère sur (?P<choices>« .+ »)$"))
def set_criterion(interface: Context, choices: str) -> None:
	"""« Seulement » ou « Cacher », la comparaison s'il y en a plusieurs, puis la valeur."""
	dialog = _criterion(interface)
	keeps, *comparison, value = _entries(choices)
	dialog.keeps.setCurrentText(keeps)
	for text in comparison:
		dialog.operator.setCurrentText(text)
	_fill(dialog.field, value)
	dialog.accept()
	found_in_tab(interface)


@when("j'annule le critère")
def cancel_criterion(interface: Context) -> None:
	_criterion(interface).reject()


# ─── Les vues enregistrées ─────────────────────────────────


@given(
	parsers.parse("un autre poste a enregistré la vue « {name} » de l'onglet Airplay, qui cache la banque « {bank} »")
)
def saved_elsewhere(empty_database: Connection, name: str, bank: str) -> None:
	view = SavedView("airplay", name, (Filter("bank", bank, keeps=False),))
	PostgresSavedViews(empty_database).save(view)


@when(parsers.parse("j'enregistre la vue « {name} » depuis l'entonnoir du tableau"))
def save_view(interface: Context, name: str) -> None:
	interface.monkeypatch.setattr(dialogs, "ask_text", lambda *_arguments, **_options: name)
	_choose(_filters(interface).menu(), "Enregistrer cette vue…")


@then(parsers.re(r"la base garde les vues (?P<names>« .+ ») de l'onglet Airplay$"))
def views_kept(empty_database: Connection, names: str) -> None:
	views = PostgresSavedViews(empty_database).views("airplay")
	assert [view.name for view in views] == _entries(names)
