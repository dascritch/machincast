"""Scénarios du plugin virtuel « api » (https://github.com/dascritch/machincast/issues/374).

Les étapes de la fenêtre et de ses menus sont dans tests/interface_steps.py.
"""

from pathlib import Path

from pytest_bdd import given, parsers, scenarios, then
from pytestqt.qtbot import QtBot
from tests.doubles.sound_ports import in_memory_sound_ports
from tests.interface_steps import Connection, Context, configuration_file, named_menu, window

from machincast.configuration import Crossfades
from machincast.interface.preferences import SERVICE, PreferencesWindow, Settings
from machincast.plugins.manifest import read

PLUGIN = Path(__file__).resolve().parents[1]

scenarios(str(PLUGIN / "tests" / "features" / "api.feature"))


@given(parsers.parse("le plugin « {name} » n'est pas activé"))
def not_enabled(interface: Context, name: str) -> None:
	assert name == "api"
	interface.api_plugin = False


@given(parsers.parse("le compte API « {name} » en base"))
def account(empty_database: Connection, name: str) -> None:
	empty_database.execute("INSERT INTO api_users (name, password_hash) VALUES (%s, 'scrypt$essai')", (name,))


@given("l'intranet allumé dans la configuration")
def intranet_on(interface: Context) -> None:
	path = configuration_file(interface)
	text = path.read_text(encoding="utf-8")
	path.write_text(text + "\n[intranet]\nenabled = true\n", encoding="utf-8")


def _entries(interface: Context) -> list[str]:
	return [action.text() for action in named_menu(interface, "Affichage").actions()]


@then(parsers.parse("le menu « Affichage » offre l'entrée « {entry} »"))
def offers(interface: Context, entry: str) -> None:
	assert entry in _entries(interface)


@then(parsers.parse("le menu « Affichage » n'offre pas l'entrée « {entry} »"))
def does_not_offer(interface: Context, entry: str) -> None:
	assert entry not in _entries(interface)


def _titles(interface: Context, qtbot: QtBot) -> list[str]:
	shown = PreferencesWindow(
		Settings(Crossfades(), None, "preecoute-factice"),
		"dummy",
		window(interface),
		kind=SERVICE,
		api_offered=window(interface).api_offered,
		sound_ports=in_memory_sound_ports(),
	)
	qtbot.addWidget(shown)
	pages = shown.ui.pages
	return [pages.tabText(index) for index in range(pages.count())]


@then(parsers.parse("les paramètres du service ont la page « {title} »"))
def has_page(interface: Context, qtbot: QtBot, title: str) -> None:
	assert title in _titles(interface, qtbot)


@then(parsers.parse("les paramètres du service n'ont pas la page « {title} »"))
def has_no_page(interface: Context, qtbot: QtBot, title: str) -> None:
	assert title not in _titles(interface, qtbot)


@then(parsers.parse("le manifest du plugin « {name} » est virtuel"))
def virtual(name: str) -> None:
	manifest = read(PLUGIN)
	assert (manifest.name, manifest.virtual) == (name, True)
