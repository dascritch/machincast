"""Scénarios du démarrage de l'interface à la connexion (https://github.com/dascritch/machincast/issues/1104).

Le répertoire autostart est celui du scénario (configuration_directory, tests/conftest.py), jamais celui du compte."""

import configparser
import dataclasses
import subprocess
import sys
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from PySide6.QtWidgets import QWidget
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast import created_files
from machincast.configuration import PROJECT_DIRECTORY, Crossfades
from machincast.interface import dialogs
from machincast.interface.preferences import INTERFACE, PreferencesWindow, Settings
from machincast.interface.sound_ports import SoundPorts
from tests.database_fixtures import configuration_test
from tests.interface_steps import Context, window

scenarios("autostart.feature")

FOREIGN = "[Desktop Entry]\nType=Application\nName=À moi\nExec=true\n"
TICKED = {"coché": True, "décoché": False, "cochée": True, "décochée": False}


@pytest.fixture
def shortcut(configuration_directory: Path) -> Path:
	return configuration_directory / "autostart" / "machincast.desktop"


# ─── Étant donné ───────────────────────────────────────────


@given("un raccourci de démarrage « machincast.desktop » posé par l'utilisateur")
def foreign(shortcut: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	shortcut.parent.mkdir(parents=True)
	shortcut.write_text(FOREIGN, encoding="utf-8")
	monkeypatch.setattr(created_files, "LIST", tmp_path / "liste-des-fichiers-crees.txt")
	monkeypatch.setattr(created_files, "CONFIGURATION", tmp_path / "machincast.toml")
	monkeypatch.setattr(created_files, "CONFIGURATION", tmp_path / "machincast.toml")


# ─── Quand ─────────────────────────────────────────────────


@when("la fenêtre des préférences de l'interface s'ouvre", target_fixture="preferences")
def open_preferences(qtbot: QtBot, sound_ports: SoundPorts) -> PreferencesWindow:
	settings = Settings(Crossfades(start=timedelta(0), end=timedelta(0)), "carte-1", "casque")
	opened = PreferencesWindow(settings, "pipewire", kind=INTERFACE, sound_ports=sound_ports)
	qtbot.addWidget(opened)
	return opened


def _answer(interface: Context, monkeypatch: pytest.MonkeyPatch, **changes: Any) -> Settings:
	"""Les réglages que la fenêtre montrait ; elle rend les mêmes, avec ces changements."""
	shown = []

	def answered(_parent: QWidget, settings: Settings, *_arguments: Any, **_keywords: Any) -> Settings:
		shown.append(settings)
		return dataclasses.replace(settings, **changes)

	monkeypatch.setattr(dialogs, "set_preferences", answered)
	window(interface)._preferences(INTERFACE)
	return shown[0]


@when(parsers.re(r"j'enregistre les préférences avec le démarrage à la connexion (?P<state>coché|décoché)"))
def save(interface: Context, monkeypatch: pytest.MonkeyPatch, state: str) -> None:
	_answer(interface, monkeypatch, autostart=TICKED[state])


@when("install.sh installe le service de diffusion")
def install_service() -> None:
	"""La commande qu'il lance, dans un processus à part."""
	command = [sys.executable, "-m", "machincast.installation", "autostart", "--config"]
	subprocess.run([*command, str(configuration_test().path)], check=True, cwd=PROJECT_DIRECTORY, timeout=60)


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.re(r"sa page « Interface » a la case « (?P<text>[^»]+) », (?P<state>cochée|décochée)"))
def box(preferences: PreferencesWindow, text: str, state: str) -> None:
	found = preferences.ui.autostart
	assert preferences.ui.page_interface.isAncestorOf(found)
	assert (found.text(), found.isChecked()) == (text, TICKED[state])
	found.click()
	assert preferences.settings().autostart is not TICKED[state]


@then(parsers.re(r"la fenêtre des préférences montre la case (?P<state>cochée|décochée)"))
def shown_box(interface: Context, monkeypatch: pytest.MonkeyPatch, state: str) -> None:
	assert _answer(interface, monkeypatch).autostart is TICKED[state]


def _entry(shortcut: Path) -> configparser.SectionProxy:
	parser = configparser.RawConfigParser(delimiters=("=",), strict=True)
	parser.read_string(shortcut.read_text(encoding="utf-8"))
	return parser["Desktop Entry"]


@then("le bureau lance « Machin interface » à la connexion")
def starts(shortcut: Path) -> None:
	entry = _entry(shortcut)
	assert entry["Exec"].endswith("/bin/Machin interface")
	assert entry["Hidden"] == "false"


@then("le bureau ne lance rien à la connexion")
def does_not_start(shortcut: Path) -> None:
	assert _entry(shortcut)["Hidden"] == "true"


@then("aucun raccourci de démarrage n'existe")
def no_shortcut(shortcut: Path) -> None:
	assert not shortcut.exists()


@then("ce raccourci est intact")
def untouched(shortcut: Path) -> None:
	assert shortcut.read_text(encoding="utf-8") == FOREIGN


@then("la barre d'état dit que le démarrage à la connexion n'a pas changé")
def said(interface: Context, shortcut: Path) -> None:
	text = window(interface).statusBar().currentMessage()
	assert f"Démarrage à la connexion inchangé : {shortcut}" in text, text


@then("install.sh ne lance « machincast.installation autostart » que dans l'installation du service")
def only_with_service() -> None:
	text = (PROJECT_DIRECTORY / "install.sh").read_text(encoding="utf-8")
	command = '"${VENV}/bin/python" -m machincast.installation autostart --config "${CONFIGURATION}"'
	start = text.index("\ninstaller_service() {")
	assert text.count(command) == 1
	assert command in text[start : text.index("\n}\n", start)]
