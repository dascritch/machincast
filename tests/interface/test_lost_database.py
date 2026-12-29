"""Scénarios de la base de données inaccessible, dans toute l'interface (https://github.com/dascritch/machincast/issues/1230)."""

import logging

import pytest
from PySide6.QtGui import QAction
from pytest_bdd import parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.interface import error_frame
from machincast.interface.sequence_card import SequenceCard
from tests.interface_steps import (
	NAME,
	Connection,
	Context,
	actions,
	list_,
	menus,
	open_window,
	opened_card,
	window,
)

scenarios("lost_database.feature")

SOON = 8000
"""Millisecondes au plus pour s'en apercevoir : le bandeau des connexions à distance lit la base toutes les 3 secondes."""


@pytest.fixture(autouse=True)
def _logged(caplog: pytest.LogCaptureFixture) -> None:
	"""Le retour de la base est une information, pas une alerte."""
	caplog.set_level(logging.INFO, logger="machincast.interface.lost_database")


@when("PostgreSQL coupe la connexion de l'interface")
def cut(interface: Context, empty_database: Connection) -> None:
	assert interface.connection is not None
	interface.reachable = False
	empty_database.execute("SELECT pg_terminate_backend(%s)", (interface.connection.info.backend_pid,))
	empty_database.commit()


@when("PostgreSQL revient")
def comes_back(interface: Context) -> None:
	interface.reachable = True


@when("la fenêtre de l'interface s'ouvre sans fichier de configuration")
def open_without_configuration(interface: Context, empty_database: Connection, qtbot: QtBot) -> None:
	open_window(interface, qtbot, with_configuration=False)


@when(parsers.parse("la séquence « {name} » s'ajoute en base pendant la panne"))
def added(empty_database: Connection, name: str) -> None:
	empty_database.execute("INSERT INTO sequences (internal_name) VALUES (%s)", (name,))


@then("le cadre rouge disparaît bientôt")
def gone(interface: Context, qtbot: QtBot) -> None:
	qtbot.waitUntil(window(interface).lost_database.frame.isHidden, timeout=SOON)


@then(parsers.re(r"les séquences en base sont (?P<names>«.+)"))
def sequences(empty_database: Connection, names: str) -> None:
	found = empty_database.execute("SELECT internal_name FROM sequences ORDER BY internal_name").fetchall()
	assert [name for (name,) in found] == NAME.findall(names)


@then(parsers.re(r"la liste montre bientôt (?P<names>«.+)"))
def listed(interface: Context, qtbot: QtBot, names: str) -> None:
	opened = list_(interface)

	def shown() -> bool:
		return [opened._name(row) for row in range(opened.model.rowCount())] == NAME.findall(names)

	qtbot.waitUntil(shown, timeout=SOON)


@then(parsers.parse("un cadre rouge dit bientôt « {text} », au-dessus des onglets"))
def said(interface: Context, qtbot: QtBot, text: str) -> None:
	main = window(interface)
	frame = main.lost_database.frame
	qtbot.waitUntil(frame.isVisible, timeout=SOON)
	assert frame.text() == text
	assert error_frame.RED in frame.styleSheet()
	assert frame.geometry().bottom() <= main.ui.tabs.geometry().top()


@then("aucun cadre rouge ne parle de la base")
def unsaid(interface: Context) -> None:
	main = window(interface)
	main.lost_database.look()
	assert not main.lost_database.frame.isVisible()


@then(parsers.parse("le journal dit une seule fois « {message} »"))
def logged_once(interface: Context, caplog: pytest.LogCaptureFixture, message: str) -> None:
	window(interface).lost_database.look()
	assert [record.getMessage() for record in caplog.records].count(message) == 1


@then("le contenu de chaque onglet est grisé")
def greyed(interface: Context) -> None:
	tabs = window(interface).ui.tabs
	assert tabs.isEnabled()
	assert tabs.count() > 1
	enabled = [tabs.tabText(index) for index in range(tabs.count()) if tabs.widget(index).isEnabled()]
	assert enabled == []


def _active(entries: list[QAction]) -> list[str]:
	return [entry.text().replace("&", "") for entry in entries if (entry.isEnabled()) and (not entry.isSeparator())]


@then(parsers.re(r"les menus actifs sont (?P<titles>«.+)"))
def active_menus(interface: Context, titles: str) -> None:
	assert _active([menu.menuAction() for menu in menus(interface)]) == NAME.findall(titles)


@then(parsers.parse("du menu « {menu} », seul « {entry} » est actif"))
def active_entry(interface: Context, menu: str, entry: str) -> None:
	assert _active(actions(interface, menu)) == [entry]


@then(parsers.parse("la fiche ouverte montre toujours le nom interne « {name} »"))
def kept(interface: Context, name: str) -> None:
	card = opened_card(interface)
	assert isinstance(card, SequenceCard)
	assert card.ui.internal_name.text() == name


@then("la fiche ouverte n'a pas d'erreur")
def without_error(interface: Context) -> None:
	assert opened_card(interface).error.isHidden()


@then(parsers.parse("la fenêtre de l'interface est fermée, après la question sur « {title} »"))
def closed(interface: Context, title: str) -> None:
	assert not window(interface).isVisible()
	assert any(title in question for question in interface.questions), interface.questions
