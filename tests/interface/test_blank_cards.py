"""Scénarios des fiches vierges (https://github.com/dascritch/machincast/issues/667).

Les étapes de la fenêtre, des listes et des fiches sont dans tests/interface_steps.py ; celles-ci ouvrent les
préférences, écrivent machincast.toml et lisent les champs d'une nouvelle fiche.
"""

import dataclasses
from collections.abc import Iterator
from datetime import timedelta
from pathlib import Path

import pytest
import tomlkit
from PySide6.QtWidgets import QCheckBox, QComboBox, QDoubleSpinBox, QWidget
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.blank_cards import BlankCards
from machincast.configuration import Crossfades
from machincast.interface import preferences, scrolling
from machincast.interface.bank_card import BankCard
from machincast.interface.blank_cards_page import BlankCardsPage
from machincast.interface.event_card import EventCard
from machincast.interface.preferences import INTERFACE, SERVICE, PreferencesWindow, Settings
from machincast.interface.sequence_card import SequenceCard
from machincast.interface.sound_card import SoundCard
from machincast.interface.sound_ports import SoundPorts
from tests.database_fixtures import configuration_test
from tests.interface_steps import Context, configuration_file, window
from tests.panel_steps import after_line

scenarios("blank_cards.feature")

FIELDS = {
	"Événement : Artiste et titre": "event_hiding",
	"Événement : Fin de la liste": "event_end_of_list",
	"Séquence : Artiste et titre": "sequence_hiding",
	"Banque : Mode": "bank_mode",
	"Banque : Artiste et titre": "bank_hiding",
	"Banque : Détection de silence": "bank_silence_detection",
	"Banque : Durée minimale des sonores": "bank_minimum_duration",
	"Banque : Durée maximale des sonores": "bank_maximum_duration",
	"Sonore : Toujours jouer sans les silences en début et en fin": "sound_silence_detection",
	"Sonore : Crossfade de début": "start_crossfade",
	"Sonore : Crossfade de fin": "end_crossfade",
}
"""Le nom de chaque champ de l'onglet, dans ses scénarios."""
TICKED = {True: ("cochée", "coché"), False: ("décochée", "décoché")}


class Opened:
	window: PreferencesWindow | None = None


@pytest.fixture
def opened() -> Opened:
	return Opened()


@pytest.fixture
def parent(qtbot: QtBot) -> Iterator[QWidget]:
	widget = QWidget()
	qtbot.addWidget(widget)
	yield widget


def page(opened: Opened) -> BlankCardsPage:
	assert opened.window is not None
	assert opened.window.blank_cards_page is not None
	return opened.window.blank_cards_page


def _field(opened: Opened, name: str) -> QWidget:
	found = page(opened).findChild(QWidget, FIELDS[name])
	assert found is not None, name
	return found


def _shown(opened: Opened, name: str) -> str:
	"""Ce que montre le champ : son choix, sa case, ou sa durée ; un crossfade décoché l'est."""
	field = _field(opened, name)
	if isinstance(field, QComboBox):
		return field.currentText()
	if isinstance(field, QCheckBox):
		return TICKED[field.isChecked()][0]
	assert isinstance(field, QDoubleSpinBox)
	box = page(opened).findChild(QCheckBox, f"has_{FIELDS[name]}")
	if (box is not None) and (not box.isChecked()):
		return TICKED[False][1]
	return field.text().replace(".", ",")


def _rule(opened: Opened, name: str, value: str) -> None:
	field = _field(opened, name)
	if isinstance(field, QComboBox):
		index = field.findText(value)
		assert index >= 0, f"{name} : « {value} » absent"
		field.setCurrentIndex(index)
		return
	if isinstance(field, QCheckBox):
		field.setChecked(value == TICKED[True][0])
		return
	assert isinstance(field, QDoubleSpinBox)
	box = page(opened).findChild(QCheckBox, f"has_{FIELDS[name]}")
	if box is not None:
		box.setChecked(True)
	field.setValue(float(value.removesuffix(" s").replace(",", ".")))


def _settings(blank: BlankCards | None = None) -> Settings:
	return Settings(Crossfades(), None, "dummy", blank_cards=(blank) or (BlankCards()))


# ─── Quand ─────────────────────────────────────────────────


@when("les préférences de l'interface s'ouvrent sur les fiches vierges par défaut")
def open_interface(sound_ports: SoundPorts, opened: Opened, parent: QWidget) -> None:
	opened.window = PreferencesWindow(_settings(), "dummy", parent, kind=INTERFACE, sound_ports=sound_ports)


@when(
	parsers.parse(
		"les préférences de l'interface s'ouvrent sur les fiches vierges par défaut, au maximum des fondus de {seconds:d}"
		" secondes"
	)
)
def open_interface_with_maximum(sound_ports: SoundPorts, opened: Opened, parent: QWidget, seconds: int) -> None:
	"""https://github.com/dascritch/machincast/issues/1019"""
	settings = dataclasses.replace(_settings(), crossfades=Crossfades(maximum=timedelta(seconds=seconds)))
	opened.window = PreferencesWindow(settings, "dummy", parent, kind=INTERFACE, sound_ports=sound_ports)


@then(parsers.parse("les crossfades de l'onglet « Réglages par défaut » vont jusqu'à {seconds:d} secondes"))
def longest_crossfades(opened: Opened, seconds: int) -> None:
	assert (page(opened).start_crossfade.maximum(), page(opened).end_crossfade.maximum()) == (seconds, seconds)


@when("les paramètres du service s'ouvrent")
def open_service(sound_ports: SoundPorts, opened: Opened, parent: QWidget) -> None:
	opened.window = PreferencesWindow(_settings(), "dummy", parent, kind=SERVICE, sound_ports=sound_ports)


@when("je règle dans l'onglet « Réglages par défaut » :")
def rule(opened: Opened, datatable: list[list[str]]) -> None:
	for name, value in datatable[1:]:
		_rule(opened, name, value)


# ─── Alors ─────────────────────────────────────────────────


def _tabs(opened: Opened) -> list[str]:
	assert opened.window is not None
	tabs = opened.window.ui.pages
	texts = []
	for index in range(tabs.count()):
		texts.append(tabs.tabText(index))
	return texts


@then("elles ont un onglet « Réglages par défaut »")
def has_tab(opened: Opened) -> None:
	assert "Réglages par défaut" in _tabs(opened), _tabs(opened)


@then("ils n'ont pas d'onglet « Réglages par défaut »")
def has_no_tab(opened: Opened) -> None:
	assert "Réglages par défaut" not in _tabs(opened), _tabs(opened)
	assert opened.window is not None
	assert opened.window.blank_cards_page is None


@then(parsers.re(r"un trait vertical sépare (?:«.+») de « (?P<right>[^»]+) »"))
def columns_separated(opened: Opened, right: str) -> None:
	assert opened.window is not None
	opened.window.resize(1400, 800)
	opened.window.ui.pages.setCurrentWidget(page(opened))
	found = page(opened).findChild(scrolling.Scrolling)
	assert isinstance(found, scrolling.Scrolling)
	assert after_line(found.content) == [right]


@then("l'onglet « Réglages par défaut » montre :")
def shows(opened: Opened, datatable: list[list[str]]) -> None:
	found = []
	for name, _value in datatable[1:]:
		found.append([name, _shown(opened, name)])
	assert found == datatable[1:]


@then("les préférences donnent les fiches vierges :")
def gives(opened: Opened, datatable: list[list[str]]) -> None:
	assert opened.window is not None
	given = opened.window.settings().blank_cards
	found = []
	for key, _value in datatable[1:]:
		found.append([key, str(getattr(given, key))])
	assert found == datatable[1:]


# ─── machincast.toml ──────────────────────────────────────


@given("un fichier de configuration avec :", target_fixture="configuration_path")
def configuration_with(tmp_path: Path, docstring: str) -> Path:
	path = tmp_path / "machincast.toml"
	text = configuration_test().path.read_text(encoding="utf-8")
	path.write_text(f"{text}\n{docstring}\n", encoding="utf-8")
	return path


@when("j'enregistre les fiches vierges d'une banque aléatoire, avec 1,5 s de crossfade de début")
def write_random(configuration_path: Path) -> None:
	preferences.write(
		configuration_path, _settings(dataclasses.replace(BlankCards(), bank_mode="random", sound_start_crossfade=1.5))
	)


@when("j'enregistre les fiches vierges par défaut")
def write_default(configuration_path: Path) -> None:
	preferences.write(configuration_path, _settings())


@then("la section [blank_cards] du fichier contient :")
def section_contains(configuration_path: Path, docstring: str) -> None:
	text = configuration_path.read_text(encoding="utf-8")
	section = text[text.index("[blank_cards]") :]
	following = section.find("\n[", 1)
	if following >= 0:
		section = section[:following]
	assert section.strip() == docstring.strip(), section


@then("le fichier n'a pas de section [blank_cards]")
def without_section(configuration_path: Path) -> None:
	assert "blank_cards" not in tomlkit.parse(configuration_path.read_text(encoding="utf-8"))


# ─── Nouvelles fiches ────────────────────────────────────


@given("le fichier de configuration de l'interface, avec :")
def interface_configuration(interface: Context, docstring: str) -> None:
	path = configuration_file(interface)
	path.write_text(f"{path.read_text(encoding='utf-8')}\n{docstring}\n", encoding="utf-8")


def _card(interface: Context) -> QWidget:
	opened = window(interface).ui.tabs.currentWidget()
	assert opened is not None
	return opened


@then(
	parsers.parse(
		"la fiche vierge montre le masquage « {hiding} », et son début et sa fin cochés, la fin de liste « {end_of_list} »",
	)
)
def event_shows(interface: Context, hiding: str, end_of_list: str) -> None:
	"""Sans fin, la fin de liste est grisée sur « Rejouer la liste » ; cocher le début puis la fin la dégrise."""
	card = _card(interface)
	assert isinstance(card, EventCard), card
	card.ui.has_start.setChecked(True)
	card.ui.has_end.setChecked(True)
	assert (card.ui.hiding.currentText(), card.ui.end_of_list.currentText()) == (hiding, end_of_list)


@then(parsers.parse("la fiche vierge montre le masquage « {hiding} »"))
def sequence_shows(interface: Context, hiding: str) -> None:
	card = _card(interface)
	assert isinstance(card, SequenceCard), card
	assert card.ui.hiding.currentText() == hiding


@then(
	parsers.re(
		r"la fiche (?:vierge|existante) montre le mode « (?P<mode>[^»]+) », le masquage « (?P<hiding>[^»]+) », la "
		r"détection de silence (?P<detection>cochée|décochée), et (?:les durées des sonores de "
		r"(?P<minimum>[\d:]+) à (?P<maximum>[\d:]+)|pas de durées des sonores)"
	)
)
def bank_shows(
	interface: Context, mode: str, hiding: str, detection: str, minimum: str | None, maximum: str | None
) -> None:
	card = _card(interface)
	assert isinstance(card, BankCard), card
	ui = card.ui
	durations: list[str | None] = []
	for box, field in ((ui.has_min_duration, ui.min_duration), (ui.has_max_duration, ui.max_duration)):
		value = None
		if box.isChecked():
			value = field.time().toString("HH:mm:ss")
		durations.append(value)
	found = (ui.mode.currentText(), ui.hiding.currentText(), ui.detection_silences.isChecked(), durations)
	assert found == (mode, hiding, detection == "cochée", [minimum, maximum])


@then(parsers.parse("la fiche vierge montre un crossfade de début de {seconds} s, et pas de crossfade de fin"))
def stream_shows(interface: Context, seconds: str) -> None:
	card = _card(interface)
	assert isinstance(card, SoundCard), card
	ui = card.ui
	found = (ui.has_start_crossfade.isChecked(), ui.start_crossfade.value(), ui.has_end_crossfade.isChecked())
	assert found == (True, float(seconds.replace(",", ".")), False)
