"""Scénarios du bandeau des plugins (https://github.com/dascritch/machincast/issues/822)."""

import logging
import re
from collections.abc import Iterator

import pytest
from PySide6.QtWidgets import QWidget
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast import plugins
from machincast.interface.plugin_banners import BANNERS, PluginBanners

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


@given(parsers.parse("un plugin « {plugin} » dont la réponse au bandeau n'est pas une liste de textes"))
def faulty(plugin: str) -> None:
	_subscribe(plugin, "pas une liste")


@when(parsers.parse("le plugin « {plugin} » ne répond plus rien au bandeau"))
def silent(plugin: str) -> None:
	ANSWERS[plugin] = []


@when("le bandeau des plugins se relit")
def refresh(banner: PluginBanners) -> None:
	banner.refresh()


@then(parsers.re(r"le bandeau montre (?P<texts>«.+»)$"))
def shows(banner: PluginBanners, texts: str) -> None:
	assert banner.texts() == re.findall(r"« ([^»]+) »", texts)
	assert not banner.isHidden()


@then("le bandeau est caché")
def hidden(banner: PluginBanners) -> None:
	assert banner.isHidden()


@then(parsers.parse("le log de l'interface consigne « {text} »"))
def logged(caplog: pytest.LogCaptureFixture, text: str) -> None:
	assert text in caplog.text, caplog.text


@pytest.fixture(autouse=True)
def capture(caplog: pytest.LogCaptureFixture) -> None:
	ANSWERS.clear()
	caplog.set_level(logging.ERROR)
