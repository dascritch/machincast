"""Scénarios des genres que l'interface montre (https://github.com/dascritch/machincast/issues/898).

Les étapes de la fenêtre sont dans tests/interface_steps.py.
"""

import re

import pytest
from PySide6.QtWidgets import QApplication, QLabel
from pytest_bdd import given, parsers, scenarios, then, when

from machincast.interface import empty_screen
from machincast.interface import window as main_window
from machincast.interface.default_screen import DefaultScreen
from tests.interface_steps import Connection, Context, window

scenarios("kinds.feature")

NAMES = re.compile(r"« ([^»]+) »")
KEYS = {"Événement": "event", "Séquence": "sequence", "Banque": "bank"}
ROWS = {"event": 0, "sequence": 1, "bank": 2}


def _names(text: str) -> list[str]:
	return NAMES.findall(text)


@given(parsers.parse("le fil musical « {name} »"))
def background(empty_database: Connection, name: str) -> None:
	empty_database.execute(
		"INSERT INTO events (internal_name, priority) VALUES (%s, 'background_programming')", (name,)
	)


@given(parsers.parse("la séquence « {name} »"))
def sequence(empty_database: Connection, name: str) -> None:
	empty_database.execute("INSERT INTO sequences (internal_name) VALUES (%s)", (name,))


@given(parsers.re(r"les banques (?P<names>.+)"))
def banks(empty_database: Connection, names: str) -> None:
	for name in _names(names):
		empty_database.execute("INSERT INTO banks (internal_name, mode) VALUES (%s, 'random')", (name,))


@given("le lancement ne crée aucun événement")
def launch_creates_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
	"""Sans le fil musical garanti au lancement (spec § 8.10)."""
	monkeypatch.setattr(main_window, "guarantee", lambda _connection: None)


@given(parsers.parse("la banque « {name} »"))
def one_bank(empty_database: Connection, name: str) -> None:
	empty_database.execute("INSERT INTO banks (internal_name, mode) VALUES (%s, 'random')", (name,))


@when(parsers.parse("un autre poste ajoute la banque « {name} »"))
def another_bank(empty_database: Connection, name: str) -> None:
	empty_database.execute("INSERT INTO banks (internal_name, mode) VALUES (%s, 'random')", (name,))


@when("une banque est effacée de la base")
def bank_erased(empty_database: Connection) -> None:
	empty_database.execute("UPDATE banks SET deleted_at = now() WHERE internal_name = 'Jingles'")


@when("les genres sont relus")
def kinds_read(interface: Context) -> None:
	window(interface)._check_empty_screens()


@when(parsers.parse("le compte cache la colonne « {title} » du tableau de l'onglet « Antenne »"))
def account_hides(interface: Context, title: str) -> None:
	screen = _home(interface)
	screen.sounds_columns.display(_column(screen, title), visible=False)


def _home(interface: Context) -> DefaultScreen:
	return window(interface).home


def _column(screen: DefaultScreen, title: str) -> int:
	return [key for key, _title in screen.AIRPLAY_COLUMNS].index(KEYS[title])


def _shown_columns(interface: Context) -> dict[str, bool]:
	screen = _home(interface)
	header = screen.ui.sounds_table.horizontalHeader()
	return {title: not header.isSectionHidden(_column(screen, title)) for title in KEYS}


@then(parsers.re(r"le tableau de l'onglet « Antenne » n'a pas les colonnes (?P<titles>.+)"))
def lacks_columns(interface: Context, titles: str) -> None:
	shown = _shown_columns(interface)
	assert [title for title in _names(titles) if shown[title]] == []


@then(parsers.parse("le tableau de l'onglet « Antenne » a la colonne « {title} »"))
def has_column(interface: Context, title: str) -> None:
	assert _shown_columns(interface)[title]


@then(parsers.re(r"l'onglet « Antenne » n'a pas les lignes (?P<titles>.+) du sonore en cours et du suivant"))
def lacks_rows(interface: Context, titles: str) -> None:
	screen = _home(interface).ui
	for form in (screen.ongoing_form, screen.next_form):
		assert [t for t in _names(titles) if form.isRowVisible(ROWS[KEYS[t]])] == []


@then(parsers.parse("l'onglet « Antenne » a la ligne « {title} » du sonore en cours"))
def has_row(interface: Context, title: str) -> None:
	assert _home(interface).ui.ongoing_form.isRowVisible(ROWS[KEYS[title]])


def _entries(interface: Context, kind: str) -> list[bool]:
	menu = window(interface).on_air_menu
	names = {
		"event": [menu.actions["restart_event"], menu.actions["event"]],
		"sequence": [menu.actions["restart_sequence"], menu.actions["sequence"], menu.sequences.menuAction()],
	}
	return [action.isVisible() for action in names[kind]]


@then("le menu de diffusion cache les entrées de l'événement, de la séquence et de la banque")
def menu_hides(interface: Context) -> None:
	menu = window(interface).on_air_menu
	assert not any(
		[*_entries(interface, "event"), *_entries(interface, "sequence"), menu.banks.menuAction().isVisible()]
	)


@then(parsers.parse("le menu de diffusion montre les entrées de {kind}"))
def menu_shows(interface: Context, kind: str) -> None:
	assert all(_entries(interface, {"l'événement": "event", "la séquence": "sequence"}[kind]))


@then(parsers.re(r"l'écran des incidents n'a pas les colonnes (?P<titles>.+)"))
def incidents_lack(interface: Context, titles: str) -> None:
	shown = _incidents_columns(interface)
	assert [title for title in _names(titles) if shown[title]] == []


@then(parsers.parse("l'écran des incidents a la colonne « {title} »"))
def incidents_have(interface: Context, title: str) -> None:
	assert _incidents_columns(interface)[title]


def _incidents_columns(interface: Context) -> dict[str, bool]:
	incidents = window(interface).incidents
	incidents.refresh()
	header = incidents.table.horizontalHeader()
	return {"Banque": not header.isSectionHidden(5), "Événement": not header.isSectionHidden(6)}


@when(
	parsers.parse("un écran vide « {name} » s'affiche dans une fenêtre de {width:d} pixels de large"),
	target_fixture="screen",
)
def empty_screen_shown(name: str, width: int) -> empty_screen.EmptyScreen:
	screen = empty_screen.EmptyScreen(empty_screen.SEQUENCES)
	screen.resize(width, 500)
	screen.show()
	QApplication.processEvents()
	return screen


@then("chaque paragraphe de l'écran vide a toute la hauteur que sa largeur demande")
def readable(screen: empty_screen.EmptyScreen) -> None:
	for label in screen.findChildren(QLabel):
		assert label.height() >= label.heightForWidth(label.width()), label.text()
