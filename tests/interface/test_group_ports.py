"""Scénarios des actions sur une sélection et de l'ajout de fichiers, sur les doublures de leurs ports
(https://github.com/dascritch/machincast/issues/1159)."""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from machincast.interface import groups
from machincast.interface.adding import add_files
from machincast.interface.group_ports import GroupPorts
from tests.doubles.card import InMemoryCard
from tests.doubles.enablings import InMemoryEnablings
from tests.doubles.groups import InMemoryGroups
from tests.doubles.sound_states import InMemorySoundStates
from tests.interface_steps import NAME

scenarios("group_ports.feature")

NOW = datetime(2026, 12, 29, 14).astimezone()
SOUNDS = {"Neige": 1, "Pluie": 2, "Vent": 3, "Soleil": 4}
BANKS = {"Titres": 11, "Jingles": 12}


@dataclass
class Bench:
	groups: InMemoryGroups = field(default_factory=InMemoryGroups)
	states: InMemorySoundStates = field(default_factory=InMemorySoundStates)
	sounds: InMemoryCard = field(default_factory=InMemoryCard)
	said: str = ""
	to_recheck: list[int] = field(default_factory=list)
	added: list[int] = field(default_factory=list)

	def ports(self) -> GroupPorts:
		return GroupPorts(self.groups, self.states, InMemoryEnablings(self.states), self.sounds)


@pytest.fixture
def bench() -> Bench:
	return Bench()


def _sounds(titles: str) -> list[int]:
	return [SOUNDS[title] for title in NAME.findall(titles)]


# ─── Étant donné ───────────────────────────────────────────


@given(
	"en mémoire, les sonores « Neige » désactivé, « Pluie » actif, « Vent » défectueux, et « Soleil » désactivé"
	" jusqu'à demain"
)
def sounds(bench: Bench) -> None:
	bench.states.stored = dict(zip(SOUNDS.values(), ("disabled", "active", "corrupt", "disabled"), strict=True))
	bench.states.starts = {SOUNDS["Soleil"]: NOW + timedelta(days=1)}


@given("en mémoire, les banques « Titres », de « Neige », et « Jingles », vide")
def banks(bench: Bench) -> None:
	bench.groups.names = {identifier: name for name, identifier in BANKS.items()}
	bench.groups.banks = {BANKS["Titres"]: [SOUNDS["Neige"]], BANKS["Jingles"]: []}


@given(parsers.parse("en mémoire, le fichier « {file} » déjà en base"))
def known_file(bench: Bench, tmp_path: Path, file: str) -> None:
	bench.sounds.sounds = {str(tmp_path / file): 1}


# ─── Quand ─────────────────────────────────────────────────


@when(parsers.re(r"j'active en mémoire (?P<titles>«.+?»)(?:, en laissant attendre (?P<waiting>«.+»))?$"))
def enable(bench: Bench, titles: str, waiting: str | None) -> None:
	bench.said, bench.to_recheck = groups.enable(bench.ports(), _sounds(titles), _sounds((waiting) or ("")), NOW)


@when(parsers.re(r"je fais en mémoire l'action « (?P<key>\w+) » sur (?P<titles>«.+?»)(?:, vers (?P<names>«.+»))?$"))
def act(bench: Bench, key: str, titles: str, names: str | None) -> None:
	run = groups.action("sound", key).run
	assert run is not None
	bench.said = run(bench.ports(), _sounds(titles), [BANKS[name] for name in NAME.findall((names) or (""))])


@when(parsers.re(r"j'ajoute en mémoire les fichiers (?P<files>«.+)"))
def adding(bench: Bench, tmp_path: Path, files: str) -> None:
	paths = [tmp_path / file for file in NAME.findall(files)]
	for path in paths:
		path.touch()
	done = add_files(bench.sounds, paths)
	bench.said, bench.added = done.text(), done.added_list


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.re(r"l'(?:action|ajout) annonce « (?P<text>.+) »$"))
def announced(bench: Bench, text: str) -> None:
	assert bench.said == text


@then(parsers.re(r"l'action demande de revérifier (?P<titles>«.+)"))
def rechecked(bench: Bench, titles: str) -> None:
	assert bench.to_recheck == _sounds(titles)


@then(parsers.parse("« {title} » est « {state} » pour l'action"))
def in_state(bench: Bench, title: str, state: str) -> None:
	assert bench.states.stored[SOUNDS[title]] == state


@then(parsers.parse("l'ajout a créé en mémoire « {file} »"))
def created(bench: Bench, tmp_path: Path, file: str) -> None:
	assert bench.added == [bench.sounds.sounds[str(tmp_path / file)]]
