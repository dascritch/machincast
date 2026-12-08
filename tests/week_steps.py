"""Les étapes partagées du premier jour de la semaine (https://github.com/dascritch/machincast/issues/762) : « Étant
donné la semaine commence le dimanche », et le premier jour que règlent les paramètres du service. Le réglage du binaire
est rendu à la fin du scénario : les autres gardent le lundi."""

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
def week_starts(monkeypatch: pytest.MonkeyPatch, day: str) -> None:
	monkeypatch.setattr(week, "_first", WEEKDAY_NAMES.index(day))


@given(parsers.parse("les paramètres du service seront réglés avec le premier jour de la semaine « {value} »"))
def adjusted_first_day(monkeypatch: pytest.MonkeyPatch, value: str) -> None:
	"""Les préférences du scénario, que la fenêtre installe à son ouverture (interface_steps.replace_dialogs), avec ce
	premier jour ; l'interface le règle pour tout le binaire : il est rendu à la fin du scénario."""
	monkeypatch.setattr(week, "_first", week.first())
	replace = interface_steps.replace_dialogs

	def replace_with_first_day(interface: Context) -> None:
		replace(interface)
		scenario = dialogs.set_preferences

		def chosen(parent: Any, shown_list: Settings, *arguments: Any, **keywords: Any) -> Settings | None:
			found = scenario(parent, shown_list, *arguments, **keywords)
			return dataclasses.replace((found) or (shown_list), first_day=value)

		interface.monkeypatch.setattr(dialogs, "set_preferences", chosen)

	monkeypatch.setattr(interface_steps, "replace_dialogs", replace_with_first_day)
