"""Scénarios du bandeau des plugins (https://github.com/dascritch/machincast/issues/822)."""

import re
from collections.abc import Iterator

import pytest
from PySide6.QtWidgets import QPushButton, QWidget
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast import plugins
from machincast.interface.plugin_banners import BANNERS, Banner, PluginBanners

scenarios("plugin_banners.feature")

ANSWERS: dict[str, object] = {}
"""Ce que répond chaque plugin du scénario."""


@pytest.fixture
def banner(qtbot: QtBot) -> Iterator[PluginBanners]:
	parent = QWidget()
	qtbot.addWidget(parent)
	yield PluginBanners(parent)
	parent.close()


def _subscribe(plugin: str, answer: object) -> None:
	ANSWERS[plugin] = answer
	plugins.active().points.subscribe(plugin, BANNERS, lambda _data: ANSWERS[plugin])


@given(parsers.re(r"un plugin « (?P<plugin>[^»]+) » qui répond au bandeau (?P<texts>«.+»)$"))
def answering(plugin: str, texts: str) -> None:
	_subscribe(plugin, re.findall(r"« ([^»]+) »", texts))


@given(parsers.parse("un plugin « {plugin} » dont la réponse au bandeau n'est pas une liste"))
def faulty(plugin: str) -> None:
	_subscribe(plugin, "pas une liste")


@given(
	parsers.parse("un plugin « {plugin} » qui répond au bandeau « {text} », avec le bouton « {label} » qui l'efface")
)
def with_button(plugin: str, text: str, label: str) -> None:
	_subscribe(plugin, [Banner(text, ((label, lambda: silent(plugin)),))])


def _buttons(banner: PluginBanners) -> list[QPushButton]:
	found: list[QPushButton] = []
	for line in banner.lines:
		found += line.findChildren(QPushButton)
	return found


def _button(banner: PluginBanners, label: str) -> QPushButton:
	(button,) = _buttons(banner)
	assert button.text() == label
	return button


@when(parsers.parse("le plugin « {plugin} » ne répond plus rien au bandeau"))
def silent(plugin: str) -> None:
	ANSWERS[plugin] = []


@when("le bandeau des plugins se relit")
def refresh(banner: PluginBanners) -> None:
	banner.refresh()


@when(parsers.parse("je clique sur « {label} » dans le bandeau"))
def click(banner: PluginBanners, label: str) -> None:
	_button(banner, label).click()


@then(parsers.re(r"le bandeau montre (?P<texts>«.+»)$"))
def shows(banner: PluginBanners, texts: str) -> None:
	assert [shown.text for shown in banner.shown] == re.findall(r"« ([^»]+) »", texts)
	assert not banner.isHidden()


@then(parsers.parse("le bandeau garde le même bouton « {label} »"))
def same_button(banner: PluginBanners, label: str) -> None:
	button = _button(banner, label)
	banner.refresh()
	assert _button(banner, label) is button


@then("le bandeau n'a plus de bouton")
def no_button(banner: PluginBanners) -> None:
	assert _buttons(banner) == []


@then("le bandeau est caché")
def hidden(banner: PluginBanners) -> None:
	assert banner.isHidden()


@pytest.fixture(autouse=True)
def capture() -> None:
	ANSWERS.clear()
