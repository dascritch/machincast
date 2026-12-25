"""Scénarios des feeds de streams : leur liste et leur fiche (https://github.com/dascritch/machincast/issues/34).

Les étapes de la fenêtre, des listes, des fiches, de la suppression et des fenêtres de dialogue sont dans
tests/interface_steps.py ; le serveur de flux local, dans tests/broadcast_steps.py.
"""

import json
import re
from dataclasses import replace
from datetime import timedelta
from pathlib import Path

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLineEdit, QPushButton
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot
from tests.database_fixtures import SECRETS_KEY
from tests.doubles.sound_ports import in_memory_sound_ports
from tests.interface_steps import NAME, Connection, Context, open_in, type_, window
from tests.preview_steps import preview_window
from tests.stream import StreamServer

from machincast import service
from machincast.interface import administrator
from machincast.interface.feed_card import FeedCard
from machincast.interface.playback_gstreamer import GStreamerPlaybacks
from machincast.interface.sound_ports import SoundPorts

PLUGIN = Path(__file__).resolve().parents[1]

scenarios(str(PLUGIN / "tests" / "features" / "feed_card.feature"))

TESTS_POLKIT = True
"""L'œil du secret d'un feed éprouve polkit (tests/conftest.py, https://github.com/dascritch/machincast/issues/804)."""
QUOTED = re.compile(r"« ([^»]*) »")
POLKIT = {"qui autorise l'action": 0, "qui refuse l'action": 1}


@pytest.fixture
def sound_ports() -> SoundPorts:
	"""Ces scénarios pré-écoutent le serveur de flux local, par GStreamer."""
	return replace(in_memory_sound_ports(), playback=GStreamerPlaybacks())


def card(interface: Context) -> FeedCard:
	opened = window(interface).ui.tabs.currentWidget()
	assert isinstance(opened, FeedCard), opened
	return opened


# ─── Étant donné ───────────────────────────────────────────


@given(parsers.re(r"le feed « (?P<name>[^»]+) » a pour adresses de secours (?P<urls>«.+»)"))
def fallback_urls(empty_database: Connection, name: str, urls: str) -> None:
	"""https://github.com/dascritch/machincast/issues/805"""
	empty_database.execute(
		"UPDATE feeds SET properties = jsonb_set(properties, '{fallback_urls}', %s::jsonb) WHERE name = %s",
		(json.dumps(QUOTED.findall(urls)), name),
	)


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


@when(
	parsers.re(
		r"j'ajoute l'adresse de secours (?:« ?(?P<url>[^»]*?) ?»|du flux « (?P<stream>[^»]+) » du serveur local)$"
	)
)
def add_fallback(
	interface: Context, qtbot: QtBot, request: pytest.FixtureRequest, url: str | None, stream: str | None
) -> None:
	"""« + » ajoute une ligne vide, en cours d'édition, qu'on saisit (https://github.com/dascritch/machincast/issues/805)."""
	ui = card(interface).ui
	qtbot.mouseClick(ui.add_fallback, Qt.MouseButton.LeftButton)
	text = url
	if stream is not None:
		text = request.getfixturevalue("server").address(stream)
	assert text is not None
	editors = []
	for editor in ui.fallback_urls.findChildren(QLineEdit):
		if editor.isVisible():
			editors.append(editor)
	assert len(editors) == 1, editors
	editors[0].setText(text)
	qtbot.keyClick(editors[0], Qt.Key.Key_Return)
	qtbot.waitUntil(lambda: ui.fallback_urls.currentItem().text() == text, timeout=2000)


def _choose_fallback(interface: Context, url: str) -> None:
	listing = card(interface).ui.fallback_urls
	found = listing.findItems(url, Qt.MatchFlag.MatchExactly)
	assert len(found) == 1, url
	listing.setCurrentItem(found[0])


@when(
	parsers.re(
		r"je (?P<action>retire|fais essayer plus tôt|fais essayer plus tard) l'adresse de secours « (?P<url>[^»]+) »"
	)
)
def fallback_action(interface: Context, qtbot: QtBot, action: str, url: str) -> None:
	ui = card(interface).ui
	_choose_fallback(interface, url)
	buttons = {
		"retire": ui.remove_fallback,
		"fais essayer plus tôt": ui.raise_fallback,
		"fais essayer plus tard": ui.lower_fallback,
	}
	qtbot.mouseClick(buttons[action], Qt.MouseButton.LeftButton)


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


# ─── Authentification (https://github.com/dascritch/machincast/issues/804) ───


@given("l'interface sans clé des secrets")
def without_key(interface: Context) -> None:
	interface.secrets_key = None


@given("le service de diffusion n'est pas installé")
def service_missing(monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setattr(service, "read_state", lambda: service.ABSENT)


@given("le service de diffusion est installé")
def service_installed(monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setattr(service, "read_state", lambda: service.ServiceState(installed=True, active="active"))


@given(parsers.re(r"polkit, (?P<answer>qui autorise l'action|qui refuse l'action), pour le secret du feed$"))
def polkit(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, answer: str) -> None:
	script = tmp_path / "pkcheck"
	script.write_text(f"#!/bin/sh\nexit {POLKIT[answer]}\n", encoding="utf-8")
	script.chmod(0o755)
	monkeypatch.setattr(administrator, "PROGRAM", str(script))


@when(
	parsers.re(
		r"je choisis l'authentification « (?P<kind>[^»]+) »(?:, compte « (?P<user>[^»]*) »)?(?:, secret « (?P<secret>[^»]*) »)?$"
	)
)
def choose_authentication(interface: Context, qtbot: QtBot, kind: str, user: str | None, secret: str | None) -> None:
	ui = card(interface).ui
	ui.authentication.setCurrentIndex(ui.authentication.findText(kind))
	if user is not None:
		type_(qtbot, ui.user, user)
	if secret is not None:
		type_(qtbot, ui.secret, secret)


@when("je clique sur l'œil du secret du feed")
def reveal(interface: Context) -> None:
	card(interface).ui.reveal.click()


@then(parsers.parse("l'authentification du feed est « {kind} », sans compte, ni en-tête, ni secret"))
def no_authentication(interface: Context, kind: str) -> None:
	opened = card(interface)
	ui = opened.ui
	assert ui.authentication.currentText() == kind
	for widget in (ui.user, ui.header, ui.secret, ui.reveal):
		assert not widget.isVisibleTo(opened), widget.objectName()


@then("l'authentification du feed montre l'en-tête et le secret, libellé « Valeur », sans compte")
def header_shown(interface: Context) -> None:
	opened = card(interface)
	ui = opened.ui
	assert (ui.header.isVisibleTo(opened), ui.secret.isVisibleTo(opened), ui.user.isVisibleTo(opened)) == (
		True,
		True,
		False,
	)
	assert ui.secret_caption.text().replace("&", "") == "Valeur"
	assert ui.header.placeholderText() == "Authorization"


@then(parsers.parse("le secret de l'authentification du feed est vide, marqué « {mark} »"))
def kept_secret(interface: Context, mark: str) -> None:
	ui = card(interface).ui
	assert (ui.secret.text(), ui.secret.placeholderText()) == ("", mark)


def _authentication(connection: Connection, name: str) -> tuple[object, ...]:
	line = connection.execute(
		"SELECT properties->'authentication'->>'kind', properties->'authentication'->>'user',"
		" properties->'authentication'->>'header',"
		" pgp_sym_decrypt(dearmor(properties->'authentication'->>'secret'), %s),"
		" properties->'authentication'->>'secret' FROM feeds WHERE name = %s",
		(SECRETS_KEY, name),
	).fetchone()
	assert line is not None
	return tuple(line)


@then(
	parsers.re(
		r"le feed « (?P<name>[^»]+) » s'authentifie en « (?P<kind>[^»]+) », (?:compte « (?P<user>[^»]+) »|en-tête « (?P<header>[^»]+) »), son secret chiffré en « (?P<secret>[^»]+) »$"
	)
)
def stored_authentication(
	empty_database: Connection, name: str, kind: str, user: str | None, header: str | None, secret: str
) -> None:
	found_kind, found_user, found_header, clear, sealed = _authentication(empty_database, name)
	assert (found_kind, found_user, found_header, clear) == (kind, user, header, secret)
	assert secret not in str(sealed)


@then(parsers.re(r"la fiche du feed montre les adresses de secours (?P<urls>aucune|«.+»)$"))
def fallbacks_shown(interface: Context, urls: str) -> None:
	ui = card(interface).ui
	shown = []
	for row in range(ui.fallback_urls.count()):
		shown.append(ui.fallback_urls.item(row).text())
	assert shown == QUOTED.findall(urls), shown


@then(parsers.re(r"le feed « (?P<name>[^»]+) » a en base les adresses de secours (?P<urls>aucune|«.+»)$"))
def fallbacks_stored(empty_database: Connection, name: str, urls: str) -> None:
	line = empty_database.execute("SELECT properties FROM feeds WHERE name = %s", (name,)).fetchone()
	assert line is not None
	assert line[0].get("fallback_urls", []) == QUOTED.findall(urls), line[0]


@then(parsers.parse("le feed « {name} » n'a pas d'authentification"))
def without_authentication(empty_database: Connection, name: str) -> None:
	line = empty_database.execute("SELECT properties ? 'authentication' FROM feeds WHERE name = %s", (name,)).fetchone()
	assert line == (False,)


@then(parsers.re(r"le secret du feed montre (?:bientôt )?« (?P<secret>[^»]+) »$"))
def revealed(interface: Context, qtbot: QtBot, secret: str) -> None:
	ui = card(interface).ui
	qtbot.waitUntil(
		lambda: (ui.secret.text() == secret) and (ui.secret.echoMode() == QLineEdit.EchoMode.Normal), timeout=5000
	)


@then(parsers.parse("le secret du feed reste masqué, et la fiche avertit « {text} »"))
def still_hidden(interface: Context, qtbot: QtBot, text: str) -> None:
	opened = card(interface)
	qtbot.waitUntil(lambda: opened.warning.text().endswith(text), timeout=5000)
	assert opened.ui.secret.echoMode() == QLineEdit.EchoMode.Password
	assert not opened.ui.reveal.isChecked()


@then("aucune question n'a été posée sur le secret")
def nothing_asked(interface: Context) -> None:
	assert interface.questions == []


@then(parsers.parse("la fiche a expliqué « {text} »"))
def explained(interface: Context, text: str) -> None:
	assert interface.questions == [f"action : Révéler le secret\n{text}"]


@then("la fiche n'est pas modifiée")
def unchanged(interface: Context) -> None:
	ui = card(interface).ui
	assert (ui.save.isEnabled(), ui.cancel.isEnabled()) == (False, False)
