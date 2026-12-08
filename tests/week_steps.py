"""Les étapes partagées du premier jour de la semaine (https://github.com/dascritch/machincast/issues/762) et du début
d'un jour du calendrier (https://github.com/dascritch/machincast/issues/787) : « Étant donné la semaine commence le
dimanche », « Étant donné un jour du calendrier commence à 4 h », et ce que règlent les paramètres du service. Les
réglages du binaire sont rendus à la fin du scénario (tests.conftest.BINARY_STATE) : les autres gardent le lundi et
minuit."""

import dataclasses
from typing import Any

import pytest
from pytest_bdd import given, parsers

from machincast.interface import dialogs
from machincast.interface.preferences import Settings
from machincast.shared import week
from tests import interface_steps
from tests.interface_steps import Context

WEEKDAY_NAMES = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")
"""Les jours, dans la numérotation de datetime.weekday()."""


@given(parsers.parse("la semaine commence le {day}"))
def week_starts(day: str) -> None:
	week._first = WEEKDAY_NAMES.index(day)


@given(parsers.parse("un jour du calendrier commence à {hour:d} h"))
def day_starts(hour: int) -> None:
	"""https://github.com/dascritch/machincast/issues/787"""
	week.configure_day(hour)


def _adjusted(monkeypatch: pytest.MonkeyPatch, **changes: Any) -> None:
	"""Les préférences du scénario, que la fenêtre installe à son ouverture (interface_steps.replace_dialogs), avec ces
	changements."""
	replace = interface_steps.replace_dialogs

	def replace_with_changes(interface: Context) -> None:
		replace(interface)
		scenario = dialogs.set_preferences

		def chosen(parent: Any, shown_list: Settings, *arguments: Any, **keywords: Any) -> Settings | None:
			found = scenario(parent, shown_list, *arguments, **keywords)
			return dataclasses.replace((found) or (shown_list), **changes)

		interface.monkeypatch.setattr(dialogs, "set_preferences", chosen)

	monkeypatch.setattr(interface_steps, "replace_dialogs", replace_with_changes)


@given(parsers.parse("les paramètres du service seront réglés avec le premier jour de la semaine « {value} »"))
def adjusted_first_day(monkeypatch: pytest.MonkeyPatch, value: str) -> None:
	_adjusted(monkeypatch, first_day=value)


@given(parsers.parse("les paramètres du service seront réglés avec le début du jour à {hour:d} h"))
def adjusted_day_start(monkeypatch: pytest.MonkeyPatch, hour: int) -> None:
	"""https://github.com/dascritch/machincast/issues/787"""
	_adjusted(monkeypatch, day_start=hour)
