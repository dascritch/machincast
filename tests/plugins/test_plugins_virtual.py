"""Étapes des plugins virtuels (https://github.com/dascritch/machincast/issues/374)."""

import dataclasses
import json
import logging
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from machincast import plugins
from machincast.configuration import Configuration, Plugins, load
from machincast.plugins import virtual
from tests.database_fixtures import configuration_test, sample_configuration_path

scenarios("plugins_virtual.feature")

COMMENT = "# mon commentaire"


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
	return {"enabled": (), "settings": {}}


@pytest.fixture
def configuration(plugin_directory: Path, settings: dict[str, Any]) -> Configuration:
	return dataclasses.replace(
		configuration_test(),
		plugins=Plugins(enabled=tuple(settings["enabled"]), directory=plugin_directory, settings={}),
	)


@pytest.fixture(autouse=True)
def forgotten_usages() -> Iterator[None]:
	before = dict(virtual.USAGES)
	yield
	virtual.USAGES.clear()
	virtual.USAGES.update(before)


@given(parsers.parse("le plugin virtuel « {name} », pour « {binary} »"))
def virtual_plugin(plugin_directory: Path, name: str, binary: str) -> None:
	directory = plugin_directory / name
	directory.mkdir()
	manifest = {
		"name": name,
		"version": "1.0",
		"description": "A function of the core",
		"binaries": [binary],
		"virtual": True,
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


@then(parsers.parse("le journal dit « {message} »"))
def journal_says(caplog: pytest.LogCaptureFixture, message: str) -> None:
	assert message in [record.getMessage() for record in caplog.records]


@given(parsers.parse("{count:d} entrées en base pour « {name} »"))
@given(parsers.parse("{count:d} entrée en base pour « {name} »"))
def entries(count: int, name: str) -> None:
	virtual.register_usage(name, lambda _connection: count)


@then(parsers.re(r"les plugins virtuels chargés sont « (?P<name>[^»]+) »$"))
def virtual_loaded(loaded: plugins.Loaded, name: str) -> None:
	assert loaded.names() == [name], loaded.refused
	assert all(each.module is None for each in loaded.plugins)


@then(parsers.parse("la fonction « {name} » est offerte"))
def offered(loaded: plugins.Loaded, name: str) -> None:
	assert loaded.enabled(name)


@then(parsers.parse("la fonction « {name} » n'est pas offerte"))
def not_offered(loaded: plugins.Loaded, name: str) -> None:
	assert not loaded.enabled(name)


@then(parsers.parse("« {name} » est verrouillé parce que « {reason} »"))
def locked(name: str, reason: str) -> None:
	assert virtual.locked(None, name) == reason  # type: ignore[arg-type]


@then(parsers.parse("« {name} » n'est pas verrouillé"))
def not_locked(name: str) -> None:
	assert virtual.locked(None, name) is None  # type: ignore[arg-type]


@given("un fichier de configuration avec un commentaire", target_fixture="path")
def configuration_file(tmp_path: Path) -> Path:
	path = tmp_path / "machincast.toml"
	path.write_text(sample_configuration_path().read_text(encoding="utf-8") + f"\n{COMMENT}\n", encoding="utf-8")
	return path


@pytest.fixture
def configuration_path(path: Path, configuration: Configuration) -> Configuration:
	return dataclasses.replace(configuration, path=path)


@when("la migration active les plugins virtuels utilisés", target_fixture="added")
def migrate(configuration_path: Configuration, caplog: pytest.LogCaptureFixture) -> list[str]:
	caplog.set_level(logging.INFO, logger="machincast.plugins")
	return virtual.activate_used(configuration_path, None)  # type: ignore[arg-type]


@then(parsers.parse("« {name} » est ajouté à [plugins] enabled"))
def added_to_file(added: list[str], path: Path, name: str) -> None:
	assert added == [name]
	assert load(path).plugins.enabled == (name,)


@then(parsers.parse("« {name} » n'est pas activé"))
def not_enabled(path: Path, name: str) -> None:
	assert name not in load(path).plugins.enabled


@then("le commentaire du fichier est resté")
def comment_kept(path: Path) -> None:
	assert COMMENT in path.read_text(encoding="utf-8")


@then("aucun plugin n'est ajouté à [plugins] enabled")
def nothing_added(added: list[str], path: Path) -> None:
	assert added == []
	assert load(path).plugins.enabled == ()
	assert COMMENT in path.read_text(encoding="utf-8")
