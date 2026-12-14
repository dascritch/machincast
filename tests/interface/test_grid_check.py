"""Scénarios de la fenêtre « Vérifier la grille » (https://github.com/dascritch/machincast/issues/703).

Les étapes de la fenêtre, des menus et des fiches sont dans tests/interface_steps.py ; celles-ci lisent la fenêtre et
la base de test.
"""

from PySide6.QtWidgets import QTreeWidget
from pytest_bdd import given, parsers, scenarios, then, when

from machincast.interface.grid_check import GridCheckWindow
from tests.interface_steps import Connection, Context, date_or_none, window

scenarios("grid_check.feature")


def _check_window(interface: Context) -> GridCheckWindow:
	found = window(interface).grid_check_window
	assert found is not None
	return found


def _texts(tree: QTreeWidget) -> list[str]:
	texts = []
	for index in range(tree.topLevelItemCount()):
		texts.append(tree.topLevelItem(index).text(0))
	return texts


def _first_column(datatable: list[list[str]]) -> list[str]:
	texts = []
	for row in datatable[1:]:
		texts.append(row[0].strip())
	return texts


@given(parsers.parse("un autre événement « {name} » en base, le lundi de {start} à {end}, depuis le {day}"))
def other_event(empty_database: Connection, name: str, start: str, end: str, day: str) -> None:
	empty_database.execute(
		"INSERT INTO events (internal_name, priority, starts_at, ends_at, recurrence_days)"
		" VALUES (%s, 'show', %s, %s, '{monday}')",
		(name, date_or_none(f"{day} {start}"), date_or_none(f"{day} {end}")),
	)


@then("la fenêtre « Vérifier la grille » ne montre aucun reste périmé")
def no_remnant(interface: Context) -> None:
	shown = _check_window(interface)
	assert _texts(shown.remnant_list) == []
	assert not shown.no_remnant.isHidden()
	assert not shown.remove_button.isEnabled()


@then("la fenêtre « Vérifier la grille » ne montre aucun chevauchement")
def no_overlap(interface: Context) -> None:
	shown = _check_window(interface)
	assert _texts(shown.overlap_list) == []
	assert not shown.no_overlap.isHidden()


@then("la fenêtre « Vérifier la grille » montre les restes périmés :")
def remnants_shown(interface: Context, datatable: list[list[str]]) -> None:
	shown = _check_window(interface)
	assert _texts(shown.remnant_list) == _first_column(datatable)
	assert shown.no_remnant.isHidden()
	assert shown.remove_button.isEnabled()


@then("la fenêtre « Vérifier la grille » montre les chevauchements :")
def overlaps_shown(interface: Context, datatable: list[list[str]]) -> None:
	shown = _check_window(interface)
	assert _texts(shown.overlap_list) == _first_column(datatable)
	assert shown.no_overlap.isHidden()


@then(parsers.parse("le bouton de la fenêtre « Vérifier la grille » s'intitule « {text} »"))
def button_text(interface: Context, text: str) -> None:
	assert _check_window(interface).remove_button.text() == text


@when("je retire les restes périmés de la fenêtre « Vérifier la grille »")
def remove(interface: Context) -> None:
	"""Le bouton, la question confirmée par le fixture interface."""
	_check_window(interface).remove_button.click()


@when("je double-clique sur le premier chevauchement de la fenêtre « Vérifier la grille »")
def open_first(interface: Context) -> None:
	tree = _check_window(interface).overlap_list
	tree.itemDoubleClicked.emit(tree.topLevelItem(0), 0)


@then(parsers.re(r"les sessions sautées en base sont (?P<skips>«.+)"))
def skips_in_database(empty_database: Connection, skips: str) -> None:
	found = []
	for name, day in empty_database.execute(
		"SELECT e.internal_name, s.day FROM event_skips s JOIN events e ON e.id = s.event_id ORDER BY e.internal_name"
	).fetchall():
		found.append(f"« {name} » le {day}")
	assert ", ".join(found) == skips
