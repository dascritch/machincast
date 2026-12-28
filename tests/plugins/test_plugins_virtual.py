"""Étapes des plugins virtuels (https://github.com/dascritch/machincast/issues/374)."""

import dataclasses
import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from machincast import plugins
from machincast.configuration import Configuration, Plugins
from machincast.plugins.manifest import read
from tests.database_fixtures import configuration_test

scenarios("plugins_virtual.feature")


@pytest.fixture
def plugin_directory(tmp_path: Path) -> Path:
	directory = tmp_path / "plugins"
	directory.mkdir()
	return directory


@pytest.fixture(autouse=True)
def forgotten_plugins() -> Iterator[None]:
	yield
	plugins.active().points.close()


@pytest.fixture
def settings() -> dict[str, Any]:
	return {"enabled": ()}


@pytest.fixture
def configuration(plugin_directory: Path, settings: dict[str, Any]) -> Configuration:
	return dataclasses.replace(
		configuration_test(),
		plugins=Plugins(enabled=tuple(settings["enabled"]), directory=plugin_directory, settings={}),
	)


@given(parsers.parse("le plugin virtuel « {name} », pour « {binary} », qui offre « {function} »"))
def virtual_plugin(plugin_directory: Path, name: str, binary: str, function: str) -> None:
	directory = plugin_directory / name
	directory.mkdir()
	manifest = {
		"name": name,
		"version": "1.0",
		"description": "A function of the core",
		"binaries": [binary],
		"virtual": True,
		"offers": [function],
	}
	(directory / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")


@given(parsers.re(r"les plugins activés « (?P<name>[^»]+) »$"))
def enabled(settings: dict[str, Any], name: str) -> None:
	settings["enabled"] = [name]


@when(parsers.parse("« {binary} » charge ses plugins"), target_fixture="loaded")
def load_plugins(configuration: Configuration, binary: str) -> plugins.Loaded:
	return plugins.load(configuration, binary)


@then("aucun plugin n'est chargé")
def none_loaded(loaded: plugins.Loaded) -> None:
	assert loaded.names() == []


@then(parsers.re(r"les plugins virtuels chargés sont « (?P<name>[^»]+) »$"))
def virtual_loaded(loaded: plugins.Loaded, name: str) -> None:
	assert loaded.names() == [name], loaded.refused
	assert all(each.module is None for each in loaded.plugins.values())


@then(parsers.parse("les fonctions offertes sont « {name} »"))
def offered(loaded: plugins.Loaded, name: str) -> None:
	assert loaded.offered == {name}


@then("aucune fonction n'est offerte")
def not_offered(loaded: plugins.Loaded) -> None:
	assert loaded.offered == frozenset()


@then(parsers.parse("le plugin « {name} » offre « {function} »"))
def offers(name: str, function: str) -> None:
	assert read(plugins.DIRECTORY / name).offers == (function,)
