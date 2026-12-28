"""Scénarios du plugin virtuel « feed » (https://github.com/dascritch/machincast/issues/374).

Les étapes de la fenêtre, de ses menus et de ses onglets sont dans tests/interface_steps.py et tests/menu_steps.py.
"""

import dataclasses
import json
import re
from pathlib import Path

from pytest_bdd import given, parsers, scenarios, then
from tests.database_fixtures import configuration_test
from tests.interface_steps import Connection, Context, named_menu, tab_title, window

from machincast import plugins
from machincast.configuration import Plugins
from machincast.interface import columns
from machincast.interface.tab_manager import ACTIVE_TAB_KEY, TAB_KEY
from machincast.plugins.manifest import read

PLUGIN = Path(__file__).resolve().parents[1]

scenarios(str(PLUGIN / "tests" / "features" / "feed.feature"))


@given(parsers.parse("le plugin « {name} » n'est pas activé"))
def not_enabled(interface: Context, name: str) -> None:
	assert name == "feed"
	interface.feed_plugin = False


@given(parsers.parse("le plugin « {name} » offre la fonction « {function} »"))
def another_plugin(tmp_path: Path, name: str, function: str) -> None:
	"""Un plugin de test, que MachinCast ne connaît pas."""
	manifest = json.loads((PLUGIN / "manifest.json").read_text(encoding="utf-8"))
	(tmp_path / "plugins" / name).mkdir(parents=True)
	(tmp_path / "plugins" / name / "manifest.json").write_text(
		json.dumps({**manifest, "name": name, "offers": [function]}), encoding="utf-8"
	)
	enabled = Plugins(enabled=(name,), directory=tmp_path / "plugins", settings={})
	plugins.load_late(dataclasses.replace(configuration_test(), plugins=enabled), "Machin_interface", name)
	assert plugins.active().names() == [name]


@given(parsers.parse("le feed « {name} » en base"))
def feed(empty_database: Connection, name: str) -> None:
	empty_database.execute("INSERT INTO feeds (name, url) VALUES (%s, 'https://radio.example/flux')", (name,))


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


@then(parsers.parse("aucun onglet « {title} » n'est ouvert"))
def no_tab(interface: Context, title: str) -> None:
	tabs = window(interface).ui.tabs
	assert title not in [tab_title(tabs, index) for index in range(tabs.count())]


@then(parsers.parse("le manifest du plugin « {name} » est virtuel"))
def virtual(name: str) -> None:
	manifest = read(PLUGIN)
	assert (manifest.name, manifest.virtual) == (name, True)
