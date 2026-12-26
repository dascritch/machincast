"""Scénarios du champ de l'emoji et des abonnements du plugin (https://github.com/dascritch/machincast/issues/909) : un champ
de texte et un formulaire, ni fiche, ni base, ni cœur."""

import dataclasses
import re
from dataclasses import dataclass
from types import SimpleNamespace
from typing import Any

import machincast_bank_as_an_emoji
import pytest
from machincast_bank_as_an_emoji import field as emoji_module
from machincast_bank_as_an_emoji import names, picker
from machincast_bank_as_an_emoji.field import EmojiField
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QFormLayout, QLabel, QLineEdit, QWidget
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from conftest import PLUGIN

scenarios(str(PLUGIN / "tests" / "features" / "emoji_field.feature"))


@dataclass
class Form:
	window: QWidget
	layout: QFormLayout
	full: QLineEdit
	field: EmojiField | None = None
	launched: list[str] = dataclasses.field(default_factory=list)
	"""Les sélecteurs d'emojis de KDE lancés."""


@pytest.fixture
def form(qtbot: QtBot) -> Form:
	window = QWidget()
	qtbot.addWidget(window)
	layout = QFormLayout(window)
	full = QLineEdit(window)
	layout.addRow(QLabel("Nom interne", window), full)
	window.show()
	return Form(window, layout, full)


def _field(form: Form) -> EmojiField:
	assert form.field is not None
	return form.field


@given(parsers.parse("un formulaire dont le nom interne est « {name} »"))
def with_name(form: Form, name: str) -> None:
	form.full.setText(name)


@given("le champ de l'emoji a pris la place du nom interne")
@when("le champ de l'emoji prend la place du nom interne")
def takes_place(form: Form) -> None:
	form.field = EmojiField(form.full, form.layout, form.window)
	form.field.read()


@when(parsers.parse("le champ choisit l'emoji « {emoji} » et le nom « {name} »"))
def chooses(form: Form, emoji: str, name: str) -> None:
	_field(form).set_emoji(emoji)
	_field(form).name.setText(name)


@when("le champ retire l'emoji")
def removes(form: Form) -> None:
	_field(form).clear.click()


@then("le formulaire montre le champ de l'emoji dans la ligne du nom interne")
def shown(form: Form) -> None:
	assert form.layout.itemAt(0, QFormLayout.ItemRole.FieldRole).widget() is _field(form)


@then("le nom interne du formulaire est caché")
def hidden(form: Form) -> None:
	assert form.full.isHidden()


@then(parsers.parse("le bouton de l'emoji dit « {emoji} » et le nom sans emoji « {name} »"))
def says(form: Form, emoji: str, name: str) -> None:
	assert (_field(form).emoji.text(), _field(form).name.text()) == (emoji, name)


@then(parsers.parse("le nom interne du formulaire est « {name} »"))
def full_name(form: Form, name: str) -> None:
	assert form.full.text() == name


@given(parsers.re(r"le sélecteur d'emojis de KDE (?P<state>installé|absent)$"))
def kde(form: Form, monkeypatch: pytest.MonkeyPatch, state: str) -> None:
	"""plasma-emojier, installé ou non ; installé, son lancement est seulement noté."""
	program = None
	if state == "installé":
		program = "/usr/bin/plasma-emojier"
	monkeypatch.setattr(emoji_module, "emojier", lambda: program)

	class Process:
		@staticmethod
		def startDetached(launched: str, _arguments: list[str]) -> bool:
			form.launched.append(launched)
			return True

	monkeypatch.setattr(picker, "QProcess", Process)
	QGuiApplication.clipboard().setText("avant le choix")


def _strip(text: str) -> str:
	"""Une cellule vide des exemples, « », est une chaîne vide."""
	return text.strip()


@then(parsers.re(r"le nom interne « (?P<name>[^»]+) » a l'emoji « ?(?P<emoji>[^»]*?) ?» et le nom « (?P<rest>[^»]+) »"))
def split(name: str, emoji: str, rest: str) -> None:
	assert names.split(name) == (_strip(emoji), rest)
	assert names.joined(_strip(emoji), rest) == name


@when("je clique sur le bouton de l'emoji")
def click_emoji(form: Form) -> None:
	_field(form).emoji.click()


@when(parsers.re(r"(?:il copie|le presse-papiers reçoit) « (?P<text>[^»]+) »(?: dans le presse-papiers)?$"))
def copied(text: str) -> None:
	QGuiApplication.clipboard().setText(text)


@when("le choix se termine, dix minutes après")
def ended(form: Form) -> None:
	kde = _field(form).kde
	assert kde is not None
	assert kde.timer.interval() == 10 * 60 * 1000
	kde.timer.timeout.emit()


@when(parsers.parse("je choisis « {emoji} » dans la grille"))
def choose_in_grid(form: Form, emoji: str) -> None:
	for button in _field(form).grid.buttons:
		if button.text() == emoji:
			button.click()
			return
	raise AssertionError(emoji)


@when(parsers.parse("je colle « {text} » dans la grille, puis Entrée"))
def paste(form: Form, text: str) -> None:
	pasted = _field(form).grid.pasted
	pasted.setText(text)
	pasted.returnPressed.emit()


@then("« Retirer l'emoji » est inactif")
def clear_inactive(form: Form) -> None:
	assert not _field(form).clear.isEnabled()


@then("le sélecteur d'emojis de KDE est lancé")
def launched(form: Form) -> None:
	assert form.launched == ["/usr/bin/plasma-emojier"]


@then("la grille d'emojis s'ouvre")
def grid_open(form: Form) -> None:
	assert _field(form).grid.isVisible()


@then("la grille d'emojis est fermée")
def grid_closed(form: Form) -> None:
	assert not _field(form).grid.isVisible()


@then(parsers.parse("le bouton de l'emoji montre « {text} »"))
def button(form: Form, text: str) -> None:
	assert _field(form).emoji.text() == text


@then(parsers.parse("le nom interne éditable est « {name} »"))
def editable(form: Form, name: str) -> None:
	assert _field(form).name.text() == name


class _Plugin:
	"""Un plugin chargé par ce binaire, qui note ses abonnements."""

	def __init__(self, executable: str) -> None:
		self.context = SimpleNamespace(executable=executable)
		self.points: list[str] = []

	def on(self, point: str, _function: Any) -> None:
		self.points.append(point)


@when(parsers.parse("le plugin de la banque en emoji s'enregistre dans « {executable} »"), target_fixture="points")
def register(executable: str) -> list[str]:
	plugin = _Plugin(executable)
	machincast_bank_as_an_emoji.register(plugin)  # type: ignore[arg-type]
	return plugin.points


@then(parsers.parse("il s'abonne seulement à {expected}"))
def subscribed(points: list[str], expected: str) -> None:
	assert points == re.findall(r"« ([^»]*) »", expected)
