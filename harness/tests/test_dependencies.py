"""Les dépendances de proche en proche, sur des imports fictifs (https://github.com/dascritch/machincast/issues/1199)."""

import subprocess
import sys
from pathlib import Path

import pytest
from harness import architecture
from harness.dependencies import Import, Imports, loops, module_of, package_of, passing_by, repository, told


def imports(*pairs: str) -> Imports:
	"""Des imports fictifs, « interface.window>player.engine », chacun à la ligne de son rang."""
	return Imports(_read(pairs))


def packages(*pairs: str) -> Imports:
	return Imports(_read(pairs), package_of)


def _read(pairs: tuple[str, ...]) -> list[Import]:
	found = []
	for line, pair in enumerate(pairs, start=1):
		importer, imported = pair.split(">")
		found.append(Import(_whole(importer), line, _whole(imported)))
	return found


def _whole(name: str) -> str:
	if name.startswith(("PySide6", "machincast_")):
		return name
	return f"machincast.{name}"


def texts(found: Imports, chains: list[tuple[str, ...]]) -> list[str]:
	return [told(found, chain).text for chain in chains]


def test_a_loop_is_told_with_its_whole_path() -> None:
	found = imports(
		"interface.window>interface.status", "interface.status>indexer.audit", "indexer.audit>interface.window"
	)
	assert texts(found, loops(found)) == ["indexer.audit:3 → interface.window:1 → interface.status:2 → indexer.audit"]


def test_a_loop_is_told_only_once_and_each_import_has_its_shortest() -> None:
	found = imports("a>b", "b>a", "b>c", "c>a", "c>d")
	assert texts(found, loops(found)) == ["a:1 → b:2 → a", "a:1 → b:3 → c:4 → a"]


def test_imports_that_never_come_back_are_no_loop() -> None:
	assert loops(imports("a>b", "b>c", "a>c")) == []


def test_packages_loop_by_different_modules() -> None:
	pairs = ("interface.window>player.outputs", "player.engine>interface.window", "interface.card>interface.window")
	assert loops(imports(*pairs)) == []
	found = packages(*pairs)
	assert texts(found, loops(found)) == ["interface.window:1 → player.engine:2 → interface.window"]


def test_a_forbidden_dependency_is_found_behind_another_module() -> None:
	found = imports("webserver.pages>cli", "cli>runs", "runs>player.saving", "webserver.app>player.engine")
	chains = passing_by(found, [("machincast.webserver", "machincast.player")])
	assert texts(found, chains) == ["webserver.pages:1 → cli:2 → runs:3 → player.saving"]


def test_a_module_missing_from_the_repository_depends_on_nothing() -> None:
	assert passing_by(imports("a>b"), [("machincast.a", "PySide6"), ("machincast.player", "machincast.a")]) == []


@pytest.mark.parametrize(
	("key", "pairs", "module"),
	[
		(
			"qt-indirect",
			("shared.text>runs", "runs>interface.columns", "interface.columns>PySide6"),
			"machincast.shared.text",
		),
		("regle-metier-indirecte", ("shared.grid_rules>audio", "audio>PySide6"), "machincast.shared.grid_rules"),
		("binaires-indirect", ("cast.link>runs", "runs>player.saving"), "machincast.cast.link"),
		("shared-indirect", ("shared.text>runs", "runs>player.saving"), "machincast.shared.text"),
		("boucle", ("runs>cli", "cli>runs"), "machincast.cli"),
		("boucle-de-paquets", ("shared.text>plugins.api", "plugins.points>shared.names"), "machincast.plugins.points"),
	],
)
def test_each_rule_finds_its_gap(key: str, pairs: tuple[str, ...], module: str) -> None:
	(rule,) = [rule for rule in architecture.IMPORT_RULES if rule.key == key]
	assert module in [found.module for found in rule.find(_read(pairs))]
	assert rule.find(_read(pairs[:-1])) == []


def test_a_path_gives_its_module() -> None:
	assert module_of("src/machincast/player/engine.py") == "machincast.player.engine"
	assert module_of("src/machincast/plugins/__init__.py") == "machincast.plugins"
	assert module_of("plugins/push/src/machincast_push/window.py") == "machincast_push.window"
	assert package_of("machincast.player.engine") == "machincast.player"
	assert package_of("machincast_push.window") == "machincast_push"


def test_the_repository_is_read_without_running_it() -> None:
	assert any(one.importer.startswith("machincast_push.") for one in repository())
	code = "import sys; from harness.dependencies import repository; repository(); print('machincast' in sys.modules)"
	said = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
	assert said.stdout == "False\n"


def test_an_import_written_outside_the_read_sources_is_not_in_the_graph(tmp_path: Path) -> None:
	generated = tmp_path / "src/machincast/interface/ui/main_window.py"
	generated.parent.mkdir(parents=True)
	generated.write_text("from machincast.interface.window import Window\n", encoding="utf-8")
	window = tmp_path / "src/machincast/interface/window.py"
	window.write_text("VALUE = 1\n", encoding="utf-8")
	for package in ("src/machincast", "src/machincast/interface", "src/machincast/interface/ui"):
		(tmp_path / package / "__init__.py").touch()
	assert repository(tmp_path) == ()
