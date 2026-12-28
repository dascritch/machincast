"""Ce que font les plugins que Machin player charge, sur du code fictif (https://github.com/dascritch/machincast/issues/1155)."""

import json
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from harness import player_plugins
from harness.source_code import Gap, Source

PLUGIN = "plugins/essai/src/machincast_essai/section.py"
REGISTER = """
from machincast_essai import textes

def register(plugin):
	from machincast_essai.toujours import commun
	if plugin.context.executable == "Machin_player":
		from machincast_essai.antenne import suivre
	if plugin.context.executable == "Machin_interface":
		from machincast_essai import ecran
	else:
		from machincast_essai import autres
	if plugin.settings.get("url"):
		from machincast_essai import adresse
	brancher(plugin)

def brancher(plugin):
	if plugin.context.executable != "Machin_player":
		from machincast_essai import intranet
		return
	try:
		import machincast_essai.branche
	except ImportError:
		pass

def jamais_appelee():
	from machincast_essai import oublie
"""
LOADED = ("__init__", "textes", "toujours", "antenne", "autres", "adresse", "branche", "suivant")
NOT_LOADED = ("ecran", "intranet", "oublie")


def lines(find: Callable[[Source], Iterator[Gap]], text: str) -> list[int]:
	return [gap.line for gap in find(Source.from_text(PLUGIN, text))]


@pytest.fixture
def plugin(tmp_path: Path) -> Path:
	"""Un plugin de Machin player et de l'interface, dans un dépôt fictif."""
	package = tmp_path / "plugins/essai/src/machincast_essai"
	package.mkdir(parents=True)
	for name in (*LOADED, *NOT_LOADED):
		(package / f"{name}.py").touch()
	(package / "__init__.py").write_text(REGISTER, encoding="utf-8")
	(package / "antenne.py").write_text("import machincast_essai.suivant\nimport json\n", encoding="utf-8")
	return package


def manifest(root: Path, *binaries: str) -> None:
	(root / "plugins/essai/manifest.json").write_text(json.dumps({"binaries": binaries}), encoding="utf-8")


def test_only_the_modules_that_machin_player_loads_count(tmp_path: Path, plugin: Path) -> None:
	manifest(tmp_path, "Machin_interface", "Machin_player")
	assert player_plugins.played_modules(tmp_path) == {
		(plugin / f"{name}.py").relative_to(tmp_path).as_posix() for name in LOADED
	}


def test_a_plugin_of_another_binary_does_not_count(tmp_path: Path, plugin: Path) -> None:
	manifest(tmp_path, "Machin_interface")
	assert plugin.is_dir()
	assert player_plugins.played_modules(tmp_path) == frozenset()


@pytest.mark.parametrize(
	("text", "found"),
	[
		("from machincast.player.outputs import hides\n", [1]),
		("def lire():\n\timport machincast.player.engine\n", [2]),
		("from machincast.plugins.on_air import Candidate\nfrom machincast.shared import protocol\n", []),
	],
)
def test_the_inside_of_the_player_is_not_imported(text: str, found: list[int]) -> None:
	assert lines(player_plugins.player_internals, text) == found


@pytest.mark.parametrize(
	("text", "found"),
	[
		("def compter():\n\tglobal TOTAL\n\tTOTAL += 1\n", [2]),
		("VUS = {}\ndef voir(sonore):\n\tVUS[sonore] = 1\n", [2]),
		("VUS: list[int] = []\ndef voir(sonore):\n\tVUS.append(sonore)\n", [2]),
		("VUS = {1: 2}\ndef oublier(sonore):\n\tdel VUS[sonore]\n", [2]),
		("VUS = {}\ndef voir(sonore):\n\treturn VUS[sonore]\n", []),
		("VUS = {}\ndef voir(vus, sonore):\n\tvus[sonore] = 1\n\tvus.update({})\n", []),
	],
)
def test_a_module_keeps_nothing(text: str, found: list[int]) -> None:
	assert lines(player_plugins.module_state, text) == found


@pytest.mark.parametrize(
	("text", "found"),
	[
		("threading.Thread(target=envoyer).start()\n", [1]),
		("minuteur = Timer(5, envoyer)\n", [1]),
		("class Envoi(threading.Thread):\n\tpass\n", [1]),
		("with ThreadPoolExecutor() as fils:\n\tpass\n", [1]),
		("subprocess.run(['ffmpeg'])\n", [1]),
		("verrou = threading.Lock()\n", []),
	],
)
def test_a_plugin_starts_no_thread(text: str, found: list[int]) -> None:
	assert lines(player_plugins.started_threads, text) == found
