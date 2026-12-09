"""Scénarios des feeds de streams : leur liste et leur fiche (https://github.com/dascritch/machincast/issues/34).

Les étapes de la fenêtre, des listes, des fiches, de la suppression et des fenêtres de dialogue sont dans
tests/interface_steps.py ; le serveur de flux local, dans tests/broadcast_steps.py.
"""

from datetime import timedelta

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QPushButton
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.interface.feed_card import FeedCard
from tests.interface_steps import NAME, Connection, Context, open_in, type_, window
from tests.preview_steps import preview_window
from tests.stream import StreamServer

scenarios("feed_card.feature")


def card(interface: Context) -> FeedCard:
	opened = window(interface).ui.tabs.currentWidget()
	assert isinstance(opened, FeedCard), opened
	return opened


# ─── Étant donné ───────────────────────────────────────────


@given(parsers.parse("le flux « {stream} » du serveur local est avare"))
def sparing(server: StreamServer, stream: str) -> None:
	server.sparing_list.add(stream)


# ─── Quand ─────────────────────────────────────────────────


@when(parsers.re(r"je saisis (?:le nom|(?P<address>l'adresse)) du feed « (?P<text>[^»]*) »"))
def enter(interface: Context, qtbot: QtBot, address: str | None, text: str) -> None:
	ui = card(interface).ui
	field = ui.name
	if address is not None:
		field = ui.url
	type_(qtbot, field, text)


@when(parsers.parse("je saisis l'adresse du flux « {stream} » du serveur local dans la fiche du feed"))
def local_address(interface: Context, qtbot: QtBot, server: StreamServer, stream: str) -> None:
	type_(qtbot, card(interface).ui.url, server.address(stream))


@when("je clique sur « Pré-écoute… » dans la fiche du feed")
def preview(interface: Context, qtbot: QtBot) -> None:
	"""https://github.com/dascritch/machincast/issues/803"""
	qtbot.mouseClick(card(interface).ui.preview, Qt.MouseButton.LeftButton)


@when(parsers.parse("j'ouvre le stream « {title} » du feed"))
def open_stream(interface: Context, qtbot: QtBot, title: str) -> None:
	open_in(qtbot, card(interface).ui.streams, title)


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.re(r"la fiche du feed montre le nom « (?P<name>[^»]*) » et l'adresse « (?P<url>[^»]*) »"))
def fields(interface: Context, name: str, url: str) -> None:
	ui = card(interface).ui
	assert (ui.name.text(), ui.url.text()) == (name.strip(), url.strip())


@then(parsers.re(r"la fiche du feed montre les streams (?P<titles>aucun|«.+)"))
def streams(interface: Context, titles: str) -> None:
	list_ = card(interface).ui.streams
	row_list = []
	for row in range(list_.count()):
		row_list.append(list_.item(row).text())
	assert row_list == NAME.findall(titles)


@then(parsers.parse("le feed « {name} » est en base, à l'adresse « {url} »"))
def in_database(empty_database: Connection, name: str, url: str) -> None:
	lines = empty_database.execute("SELECT url FROM feeds WHERE name = %s", (name,)).fetchall()
	assert lines == [(url,)]


@then(parsers.parse("le stream « {title} » joue l'adresse « {url} »"))
def played_address(empty_database: Connection, title: str, url: str) -> None:
	lines = empty_database.execute(
		"SELECT COALESCE(s.stream_url, m.url) FROM sounds s LEFT JOIN feeds m ON m.id = s.feed_id WHERE s.title = %s",
		(title,),
	).fetchall()
	assert lines == [(url,)]


@then(
	parsers.re(
		r"le bouton « Pré-écoute… » de la fiche du feed est (?P<state>actif|inactif)(?:, avec l'infobulle « (?P<tooltip>[^»]+) »)?$"
	)
)
def preview_button(interface: Context, state: str, tooltip: str | None) -> None:
	button = card(interface).ui.preview
	assert button.isEnabled() == (state == "actif")
	if tooltip is not None:
		assert button.toolTip() == tooltip


@then("la fiche du feed n'a pas de bouton « Tester le flux »")
def no_trial(interface: Context) -> None:
	opened = card(interface)
	assert not hasattr(opened.ui, "test")
	texts = []
	for button in opened.findChildren(QPushButton):
		texts.append(button.text())
	assert "Tester le flux" not in texts, texts


@then(parsers.parse("la pré-écoute montre l'adresse du flux « {stream} » du serveur local"))
def preview_address(interface: Context, server: StreamServer, stream: str) -> None:
	assert preview_window(interface).ui.source.text() == server.address(stream)


# ─── Mémoire tampon (https://github.com/dascritch/machincast/issues/351) ───


@when(parsers.parse("je règle la mémoire tampon du feed à {seconds:d} secondes"))
def set_buffer(interface: Context, seconds: int) -> None:
	card(interface).ui.buffer.setValue(seconds)


@then(parsers.parse("la fiche du feed montre une mémoire tampon de « {text} », réglable de 2 à 10 secondes"))
def buffer_shown(interface: Context, text: str) -> None:
	ui = card(interface).ui
	assert ui.buffer_value.text() == text
	assert (ui.buffer.minimum(), ui.buffer.maximum()) == (2, 10)


@then(parsers.parse("le feed « {name} » a en base une mémoire tampon de {seconds:d} secondes"))
def buffer_saved(empty_database: Connection, name: str, seconds: int) -> None:
	line = empty_database.execute("SELECT buffer_duration FROM feeds WHERE name = %s", (name,)).fetchone()
	assert line == (timedelta(seconds=seconds),), line
