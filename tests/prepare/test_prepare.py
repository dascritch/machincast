"""Scénarios de Machin prepare (https://github.com/dascritch/machincast/issues/372)."""

import argparse
import dataclasses
import re
import shutil
from pathlib import Path

import pytest
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot
from tests.database_fixtures import configuration_test

from machincast.configuration import Configuration, load
from machincast.prepare import __main__ as prepare_main
from machincast.prepare import choices as prepare_choices
from machincast.prepare.scenarios import SCENARIOS
from machincast.prepare.wizard import PrepareWizard

scenarios("prepare.feature")

NAMES = re.compile(r"« ([^»]*) »")
PLUGINS = Path(__file__).resolve().parents[2] / "plugins"


@dataclasses.dataclass
class State:
	wizard: PrepareWizard | None = None
	file: Path | None = None
	before: str = ""
	enabled: tuple[str, ...] = ()
	exit_code: int | None = None


@pytest.fixture
def state(tmp_path: Path) -> State:
	return State(file=tmp_path / "machincast.toml")


def _scenario(name: str) -> object:
	return next(scenario for scenario in SCENARIOS if name in (scenario.name, scenario.key))


@then(parsers.re(r"Machin prepare propose les scénarios (?P<names>.+)"))
def proposes(names: str) -> None:
	assert [scenario.name for scenario in SCENARIOS] == NAMES.findall(names)


@then("chaque scénario a une description et des plugins qui existent")
def described() -> None:
	for scenario in SCENARIOS:
		assert scenario.description != ""
		assert [name for name in scenario.plugins if not (PLUGINS / name / "manifest.json").is_file()] == []


@then(parsers.parse("le scénario « {name} » présélectionne « {plugin} »"))
def preselects(name: str, plugin: str) -> None:
	assert plugin in _scenario(name).plugins  # type: ignore[attr-defined]


@given(parsers.re(r"un fichier machincast.toml dont les plugins activés sont (?P<names>.+)"))
def file_with_plugins(state: State, names: str) -> None:
	assert state.file is not None
	shutil.copyfile(configuration_test().path, state.file)
	state.enabled = tuple(NAMES.findall(names))
	prepare_choices.write(
		state.file,
		prepare_choices.Choices("fr", "Avant", _scenario("skip")),
		state.enabled,  # type: ignore[arg-type]
	)
	state.before = state.file.read_text(encoding="utf-8")


@when(
	parsers.re(
		r"l'installateur choisit la langue « (?P<language>[^»]*) », nomme la radio « (?P<name>[^»]*) »"
		r" et prend le scénario « (?P<scenario>[^»]*) »"
	)
)
def chooses(state: State, qtbot: QtBot, language: str, name: str, scenario: str) -> None:
	wizard = PrepareWizard("system", "")
	qtbot.addWidget(wizard)
	wizard.language_page.language.setCurrentIndex(wizard.language_page.language.findData(language))
	wizard.name_page.name.setText(name.strip())
	wizard.scenario_page.scenarios.setCurrentRow(SCENARIOS.index(_scenario(scenario)))  # type: ignore[arg-type]
	state.wizard = wizard


@then(parsers.parse("l'assistant rend la langue « {language} », le nom « {name} » et le scénario « {key} »"))
def returned(state: State, language: str, name: str, key: str) -> None:
	assert state.wizard is not None
	chosen = state.wizard.choices()
	assert (chosen.language, chosen.radio_name, chosen.scenario.key) == (language, name, key)


@then("la page du nom de la radio n'est pas complète")
def incomplete(state: State) -> None:
	assert state.wizard is not None
	assert not state.wizard.name_page.isComplete()


@when("ses choix sont écrits")
def written(state: State) -> None:
	assert (state.wizard is not None) and (state.file is not None)
	prepare_choices.write(state.file, state.wizard.choices(), state.enabled)


@then(parsers.parse("le fichier machincast.toml a la langue « {language} » et le nom de radio « {name} »"))
def file_has(state: State, language: str, name: str) -> None:
	assert state.file is not None
	loaded = load(state.file)
	assert (loaded.service.language, loaded.metadata.public_text) == (language, name)


@then(parsers.re(r"le fichier machincast.toml active (?P<names>.+)"))
def file_enables(state: State, names: str) -> None:
	assert state.file is not None
	assert list(load(state.file).plugins.enabled) == NAMES.findall(names)


@when("Machin prepare s'achève")
def finishes(state: State, monkeypatch: pytest.MonkeyPatch) -> None:
	"""L'assistant, accepté, sans fenêtre à montrer : ses choix vont au fichier, sauf ceux de « sauter »."""
	assert (state.wizard is not None) and (state.file is not None)
	wizard = state.wizard
	monkeypatch.setattr(prepare_main, "available_display", lambda: True)
	monkeypatch.setattr(prepare_main, "PrepareWizard", lambda *_args: wizard, raising=False)
	monkeypatch.setattr(wizard, "exec", lambda: True)
	monkeypatch.setattr("machincast.prepare.wizard.PrepareWizard", lambda *_args: wizard)
	configuration: Configuration = dataclasses.replace(load(state.file), path=state.file)
	state.exit_code = prepare_main.run(configuration, argparse.Namespace())


@then("le fichier machincast.toml est resté tel quel")
def unchanged(state: State) -> None:
	assert state.file is not None
	assert state.file.read_text(encoding="utf-8") == state.before


@when("Machin prepare se lance sans affichage graphique")
def without_display(state: State, monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setattr(prepare_main, "available_display", lambda: False)
	state.exit_code = prepare_main.run(configuration_test(), argparse.Namespace())


@then(parsers.parse("son code de sortie est {code:d}"))
def exit_code(state: State, code: int) -> None:
	assert state.exit_code == code
