"""Scénarios des banques colorées (https://github.com/dascritch/machincast/issues/1312), sur la doublure de leur port."""

from dataclasses import dataclass, field
from typing import Any

import pytest
from colour_doubles import InMemoryColours
from machincast_color_the_banks import section
from machincast_color_the_banks.palette import Palette
from machincast_color_the_banks.section import ColourSection
from machincast_color_the_banks.settings import ColoursSettings
from PySide6.QtWidgets import QComboBox, QFormLayout, QLabel, QWidget
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from conftest import PLUGIN

scenarios(str(PLUGIN / "tests" / "features" / "color_the_banks.feature"))


@dataclass
class Context:
	parent: QWidget
	repository: InMemoryColours = field(default_factory=InMemoryColours)
	now: float = 1000.0
	palette: Palette = field(init=False)
	settings: ColoursSettings | None = None
	section: ColourSection | None = None
	bank: int | None = None
	changes: int = 0

	def __post_init__(self) -> None:
		self.palette = Palette(self.repository.opened, lambda: self.now)

	def identifier(self, name: str) -> int:
		(found,) = [bank for bank, known in self.repository.names.items() if known == name]
		return found

	def changed(self) -> None:
		self.changes += 1


@pytest.fixture
def context(qtbot: QtBot) -> Context:
	parent = QWidget()
	qtbot.addWidget(parent)
	return Context(parent)


@given(parsers.parse("la banque « {name} », à la couleur « {colour} »"))
def coloured(context: Context, name: str, colour: str) -> None:
	context.repository.write_colour(context.repository.add_bank(name), colour)


@given(parsers.parse("la banque « {name} », sans couleur"))
def plain(context: Context, name: str) -> None:
	context.repository.add_bank(name)


@when(parsers.parse("un autre poste donne à « {name} » la couleur « {colour} »"))
def elsewhere(context: Context, name: str, colour: str) -> None:
	context.repository.write_colour(context.identifier(name), colour)


@when(parsers.parse("{seconds:d} secondes passent"))
def time_passes(context: Context, seconds: int) -> None:
	context.now += seconds


@when("la base devient injoignable")
def unreachable(context: Context) -> None:
	context.repository.reachable = False


ANSWER = r"la (?P<place>cellule|frise) (?:de « (?P<bank>[^»]+) »|d'une banque inconnue) "


@when(parsers.re(ANSWER + r"est « (?P<colour>[^»]+) »$"))
@then(parsers.re(ANSWER + r"est « (?P<colour>[^»]+) »$"))
@then(parsers.re(ANSWER + r"n'a pas de (?P<nothing>couleur)$"))
def answers(context: Context, place: str, bank: str | None, colour: str | None = None) -> None:
	data = {"bank": (bank) or ("Oubliée"), "timeline": place == "frise"}
	assert context.palette.answer(data) == colour


# ─── La fenêtre ────────────────────────────────────────────


def _settings(context: Context) -> ColoursSettings:
	assert context.settings is not None
	return context.settings


@when("la fenêtre du plugin s'ouvre")
def opens(context: Context) -> None:
	context.settings = ColoursSettings(context.repository.opened, context.palette.forget, context.parent)


@when(parsers.parse("je coche « {text} »"))
def ticks(context: Context, text: str) -> None:
	box = _settings(context).timeline
	assert (box.text(), box.isChecked()) == (text, False)
	box.click()


@then(parsers.re(r"« (?P<text>.+) » est (?P<state>cochée|décochée)$"))
def ticked(context: Context, text: str, state: str) -> None:
	box = _settings(context).timeline
	assert (box.text(), box.isChecked()) == (text, state == "cochée")


@then(parsers.re(r"la fenêtre dit « (?P<text>.+) »$"))
def says(context: Context, text: str) -> None:
	assert _settings(context).message.text() == text


# ─── La fiche ──────────────────────────────────────────────


def _section(context: Context) -> ColourSection:
	assert context.section is not None
	return context.section


@when(parsers.re(r"la fiche (?:de « (?P<name>[^»]+) »|d'une nouvelle banque) s'ouvre$"))
def card_opens(context: Context, name: str | None) -> None:
	if name is not None:
		context.bank = context.identifier(name)
	form = QFormLayout(context.parent)
	mode, hiding = QComboBox(), QComboBox()
	form.addRow("Mode", mode)
	form.addRow("Artiste et titre", hiding)
	context.section = ColourSection(context.repository, form, mode, context.palette.forget, context.parent)
	context.section.read(context.bank)
	context.section.changed.connect(context.changed)
	captions = [form.itemAt(row, QFormLayout.ItemRole.LabelRole).widget() for row in range(form.rowCount())]
	assert [caption.text() for caption in captions if isinstance(caption, QLabel)] == [
		"Mode",
		"Cou&leur",
		"Artiste et titre",
	]


@when(parsers.parse("je choisis la couleur « {colour} »"))
def chooses(context: Context, monkeypatch: pytest.MonkeyPatch, colour: str) -> None:
	def chosen(_parent: QWidget, _current: str) -> str:
		return section.QColor(colour).name()

	monkeypatch.setattr(section, "choose_colour", chosen)
	_section(context).choice.click()


@when("j'abandonne le choix de la couleur")
def abandons(context: Context, monkeypatch: pytest.MonkeyPatch) -> None:
	def chosen(_parent: QWidget, _current: str) -> Any:
		return None

	monkeypatch.setattr(section, "choose_colour", chosen)
	_section(context).choice.click()


@when("je retire la couleur")
def removes(context: Context) -> None:
	_section(context).removal.click()


@when("la fiche s'enregistre")
def saves(context: Context) -> None:
	assert context.bank is not None
	_section(context).write(context.bank)


@then(
	parsers.re(
		r"la ligne « Couleur » montre « (?P<text>[^»]+) », (?P<removal>et de quoi la retirer|sans rien à retirer)$"
	)
)
def line_shows(context: Context, text: str, removal: str) -> None:
	shown = _section(context)
	assert (shown.choice.text(), shown.removal.isHidden()) == (text, removal == "sans rien à retirer")
	assert (text in shown.choice.styleSheet()) == (text.startswith("#"))


@then(parsers.re(r"la fiche (?P<state>est|n'est pas) modifiée$"))
def modified(context: Context, state: str) -> None:
	assert (context.changes > 0) == (state == "est")
