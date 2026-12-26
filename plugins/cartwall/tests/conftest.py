"""Les fixtures et les étapes communes des scénarios du cartouchier (https://github.com/dascritch/machincast/issues/512).

Ils se jouent sur des boutons en mémoire (cartwall_doubles.InMemoryButtons), ou, à l'étape « la base de test », sur celle
de MachinCast (tests/conftest.py) : les migrations du cartouchier s'y appliquent au premier scénario qui la demande, et
s'annulent à la fin de la session, pour que les scénarios du cœur ne voient jamais sa table.
"""

import re
import sys
from collections.abc import Iterator
from dataclasses import dataclass, field, replace
from pathlib import Path

import psycopg
import pytest
from pytest_bdd import given, parsers, when

ROOT = Path(__file__).resolve().parents[3]
PLUGIN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import tests  # noqa: E402, F401  # fixe la langue des textes, avant tout import de MachinCast

sys.path.insert(0, str(PLUGIN / "src"))

from cartwall_doubles import Base, InMemoryButtons, Scene  # noqa: E402
from machincast_cartwall.buttons import Fields, target_kind  # noqa: E402
from machincast_cartwall.buttons_postgres import PostgresButtons  # noqa: E402
from machincast_cartwall.buttons_repository import ButtonsRepository  # noqa: E402
from tests.database_fixtures import configuration_test, sample_database_parameters  # noqa: E402

from machincast import plugins  # noqa: E402
from machincast.database import url_yoyo  # noqa: E402
from machincast.plugins import schema  # noqa: E402
from machincast.plugins.manifest import read  # noqa: E402
from machincast.plugins.points import Points  # noqa: E402
from machincast.plugins.repository import Opener  # noqa: E402

pytest_plugins = ["tests.conftest"]

Connection = psycopg.Connection[tuple[object, ...]]

_applied = False


def _url() -> str:
	return url_yoyo(*sample_database_parameters())


@pytest.fixture
def base(empty_database: Connection) -> Connection:
	"""La base de test vide, avec la table du cartouchier."""
	global _applied
	schema.apply(_url(), PLUGIN)
	_applied = True
	return empty_database


@pytest.fixture(scope="session", autouse=True)
def cartwall_cancelled() -> Iterator[None]:
	"""Les migrations du cartouchier s'annulent à la fin de la session."""
	yield
	if _applied:
		schema.cancel(_url(), PLUGIN)


def plugin(executable: str, points: Points) -> plugins.Plugin:
	"""Le cartouchier, tel que ce binaire le charge, sur la base de test à la place de celle de production."""
	configuration = configuration_test()
	database = replace(configuration.database, production=configuration.database.test)
	binary = plugins.Context("0.9", executable, replace(configuration, database=database), {}, {}, plugins.Live())
	return plugins.Plugin(read(PLUGIN), PLUGIN, binary, points)


@dataclass
class Stage:
	"""Où se joue le scénario : en mémoire, ou dans la base de test."""

	memory: InMemoryButtons = field(default_factory=InMemoryButtons)
	base: Base | None = None

	@property
	def scene(self) -> Scene:
		return (self.base) or (self.memory)

	def opener(self, executable: str) -> Opener[ButtonsRepository]:
		"""De quoi ouvrir le dépôt, au rôle de ce binaire en base."""
		if self.base is None:
			return self.memory.opened
		return plugin(executable, Points()).repository(PostgresButtons)


@pytest.fixture
def stage() -> Stage:
	return Stage()


@given("la base de test")
def on_base(base: Connection, stage: Stage) -> None:
	stage.base = Base(base)


@given("une base injoignable")
@when("la base devient injoignable")
def unreachable(stage: Stage) -> None:
	stage.memory.reachable = False


@given(parsers.re(r"les comptes (?P<names>«.+») du cartouchier$"))
def accounts(stage: Stage, names: str) -> None:
	for name in re.findall(r"« ([^»]+) »", names):
		stage.scene.add_account(name)


@given("aucun compte du cartouchier")
def no_account(stage: Stage) -> None:
	stage.memory = InMemoryButtons()


@given(parsers.re(r"la banque « (?P<name>[^»]+) »(?P<marked>, marquée « ne pas répéter »)?$"))
def bank(stage: Stage, name: str, marked: str | None) -> None:
	stage.scene.add_target("bank", name, no_repeat=marked is not None)


@given(parsers.parse("la séquence « {name} »"))
def sequence(stage: Stage, name: str) -> None:
	stage.scene.add_target("sequence", name)


@given(parsers.parse("l'événement de secours « {name} »"))
def fallback(stage: Stage, name: str) -> None:
	stage.scene.add_target("fallback", name)


@given(parsers.parse("le feed « {name} »"))
def feed(stage: Stage, name: str) -> None:
	stage.scene.add_target("feed", name)


@given(parsers.parse("la séquence « {name} » supprimée"))
def deleted(stage: Stage, name: str) -> None:
	stage.scene.delete_target("sequence", name)


@given(parsers.parse("le sonore à l'antenne vient de la banque « {name} »"))
def on_air_from(stage: Stage, name: str) -> None:
	stage.scene.play_from(name)


@given(parsers.parse("les boutons de « {user} » :"))
def buttons(stage: Stage, user: str, datatable: list[list[str]]) -> None:
	"""Réglés par le dépôt, au rôle de l'interface : la suite de contrat le vérifie."""
	account = stage.scene.account(user)
	with stage.opener("Machin_interface")() as repository:
		for row in datatable[1:]:
			label, colour, action, target, blank = [cell.strip() for cell in row]
			kind = target_kind(action)
			aimed = None
			if kind is not None:
				aimed = stage.scene.target(kind, target)
			repository.add(account, Fields(label, colour, action, aimed, (blank) or (None)))
