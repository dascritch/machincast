"""Scénarios du plugin virtuel « simulation » (https://github.com/dascritch/machincast/issues/374).

Les étapes de la fenêtre, de ses menus et de ses onglets sont dans tests/interface_steps.py et tests/menu_steps.py.
"""

import re
from pathlib import Path

from pytest_bdd import given, parsers, scenarios, then
from tests.interface_steps import Context, named_menu, tab_title, window

from machincast.interface import columns
from machincast.interface.tab_manager import ACTIVE_TAB_KEY, TAB_KEY
from machincast.plugins.manifest import read

PLUGIN = Path(__file__).resolve().parents[1]

scenarios(str(PLUGIN / "tests" / "features" / "simulation_plugin.feature"))


@given(parsers.parse("le plugin « {name} » n'est pas activé"))
def not_enabled(interface: Context, name: str) -> None:
	assert name == "simulation"
	interface.simulation_plugin = False


@given(parsers.re(r"les onglets retenus (?P<keys>«.+)"))
def retained_tabs(keys: str) -> None:
	settings = columns.settings()
	settings.setValue(TAB_KEY, re.findall(r"« ([^»]*) »", keys))
	settings.setValue(ACTIVE_TAB_KEY, "on_air")


def _entries(interface: Context) -> list[str]:
	return [action.text() for action in named_menu(interface, "Affichage").actions()]


@then(parsers.parse("le menu « Affichage » offre l'entrée « {entry} »"))
def offers(interface: Context, entry: str) -> None:
	assert entry in _entries(interface)


@then(parsers.parse("le menu « Affichage » n'offre pas l'entrée « {entry} »"))
def does_not_offer(interface: Context, entry: str) -> None:
	assert entry not in _entries(interface)


@then(parsers.parse("la fenêtre n'a pas d'onglet « {title} »"))
def has_no_tab(interface: Context, title: str) -> None:
	tabs = window(interface).ui.tabs
	assert title not in [tab_title(tabs, index) for index in range(tabs.count())]


@then(parsers.parse("le manifest du plugin « {name} » est virtuel"))
def virtual(name: str) -> None:
	manifest = read(PLUGIN)
	assert (manifest.name, manifest.virtual) == (name, True)
