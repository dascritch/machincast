"""Scénarios du champ de l'emoji seul (https://github.com/dascritch/machincast/issues/909) : un champ de texte et un
formulaire, ni fiche, ni base, ni cœur."""

from dataclasses import dataclass

import pytest
from machincast_bank_as_an_emoji.field import EmojiField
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
