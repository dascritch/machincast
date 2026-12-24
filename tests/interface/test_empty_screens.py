"""Scénarios des écrans vides de la prise en main (https://github.com/dascritch/machincast/issues/882).

Les étapes de la fenêtre sont dans tests/interface_steps.py.
"""

from datetime import datetime

import pytest
from PySide6.QtWidgets import QLabel, QPushButton, QWidget
from pytest_bdd import given, parsers, scenarios, then, when

from machincast.interface import window as main_window
from machincast.interface.empty_screen import EmptyScreen
from machincast.interface.event_card import EventCard
from tests.interface_steps import NAME, Connection, Context, tab, window
from tests.waiting import searched

scenarios("empty_screens.feature")


def _screen(interface: Context, title: str) -> QWidget:
	"""L'onglet, une fois lu : une liste se lit hors du fil de l'interface."""
	screen = window(interface).ui.tabs.widget(tab(interface, title))
	searched(screen)
	return screen


def _invitation(interface: Context, title: str) -> EmptyScreen | None:
	"""L'invitation de l'onglet, si elle se montre."""
	screen = _screen(interface, title)
	found = screen.findChildren(EmptyScreen)
	shown = [candidate for candidate in found if candidate.isVisibleTo(screen)]
	return next(iter(shown), None)


@given("le lancement ne crée aucun événement")
def launch_creates_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
	"""Sans le fil musical garanti au lancement (spec § 8.10)."""
	monkeypatch.setattr(main_window, "guarantee", lambda _connection: None)


@when(parsers.parse("un autre poste ajoute le fil musical « {name} »"))
def add_background(empty_database: Connection, name: str) -> None:
	empty_database.execute(
		"INSERT INTO events (internal_name, priority) VALUES (%s, 'background_programming')", (name,)
	)


@when(parsers.parse("un autre poste ajoute l'émission « {name} » du {day}, de {start} à {end}"))
def add_show(empty_database: Connection, name: str, day: str, start: str, end: str) -> None:
	empty_database.execute(
		"INSERT INTO events (internal_name, priority, starts_at, ends_at) VALUES (%s, 'show', %s, %s)",
		(
			name,
			datetime.fromisoformat(f"{day} {start}").astimezone(),
			datetime.fromisoformat(f"{day} {end}").astimezone(),
		),
	)


@when(parsers.parse("je filtre la liste par « {text} »"))
def filter_list(interface: Context, text: str) -> None:
	window(interface).ui.tabs.currentWidget().filter_.setText(text)  # type: ignore[attr-defined]


@then(parsers.re(r"l'onglet « (?P<title>[^»]+) » (?:montre|demande) l'invitation « (?P<text>[^»]+) »"))
@then(parsers.re(r"l'invitation de l'onglet « (?P<title>[^»]+) » demande « (?P<text>[^»]+) »"))
def invitation_says(interface: Context, title: str, text: str) -> None:
	found = _invitation(interface, title)
	assert found is not None, f"aucune invitation dans « {title} »"
	texts = [label.text() for label in found.findChildren(QLabel)]
	assert text in texts, texts


@then(parsers.re(r"l'invitation de l'onglet « (?P<title>[^»]+) » propose (?P<buttons>«.+)"))
def invitation_offers(interface: Context, title: str, buttons: str) -> None:
	found = _invitation(interface, title)
	assert found is not None, f"aucune invitation dans « {title} »"
	assert [button.text() for button in found.findChildren(QPushButton)] == NAME.findall(buttons)


@then(parsers.parse("l'onglet « {title} » n'a pas d'invitation"))
def no_invitation(interface: Context, title: str) -> None:
	assert _invitation(interface, title) is None


@then(parsers.parse("l'onglet « {title} » ne montre pas son écran par défaut"))
def home_hidden(interface: Context, title: str) -> None:
	assert not window(interface).home.content_enabled()


@then(parsers.re(r"le tableau de l'onglet « (?P<title>[^»]+) » est (?P<state>caché|visible)"))
def table(interface: Context, title: str, state: str) -> None:
	screen = _screen(interface, title)
	assert screen.table.isVisibleTo(screen) == (state == "visible")  # type: ignore[attr-defined]


@then(parsers.parse("la priorité de la fiche est « {text} »"))
def priority(interface: Context, text: str) -> None:
	card = window(interface).ui.tabs.currentWidget()
	assert isinstance(card, EventCard)
	assert card.ui.priority.currentText() == text


@then(parsers.parse("l'information dit « {text} »"))
def information_says(interface: Context, text: str) -> None:
	assert any(question.endswith(f" : {text}") for question in interface.questions), interface.questions


@then("aucune information n'est donnée")
def no_information(interface: Context) -> None:
	assert not any(question.startswith("information : ") for question in interface.questions)
