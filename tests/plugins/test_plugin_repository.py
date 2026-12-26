"""Scénarios du dépôt d'un plugin, construit par le cœur (https://github.com/dascritch/machincast/issues/925).

La connexion est un simple nom, que le dépôt reprend dans le sien ; seul le scénario de la validation va à la base de
test.
"""

from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from machincast import database
from machincast.configuration import Database
from machincast.plugins import Context, Live, Plugin
from machincast.plugins.points import Points
from machincast.plugins.repository import Opener, Unreachable
from tests.database_fixtures import sample_database_parameters

scenarios("plugin_repository.feature")

POINT = "interface.event_card"
OPEN_CONNECTION = database.open_connection
"""La vraie ouverture, que les scénarios remplacent."""
PARENT = "la fiche"


class Bench:
	"""Le registre, et ce que chaque plugin a reçu."""

	def __init__(self) -> None:
		self.points = Points()
		self.received: dict[str, Mapping[str, Any]] = {}
		self.openers: dict[str, Opener[str]] = {}
		self.opened = ""
		self.lines: Opener[Callable[..., Any]]
		self.error = ""

	def subscribe(self, plugin: str) -> None:
		self.points.subscribe(plugin, POINT, lambda data: self.received.update({plugin: data}))


@pytest.fixture
def bench() -> Bench:
	return Bench()


@given("les points d'extension d'un binaire")
def points(bench: Bench) -> None:
	assert bench.points.subscribers(POINT) == []


@given(parsers.parse("le plugin « {plugin} », qui déclare son dépôt, abonné à la fiche d'un événement"))
def with_repository(bench: Bench, plugin: str) -> None:
	bench.points.repository(plugin, lambda connection: f"{plugin} sur {connection}")
	bench.subscribe(plugin)


@given(parsers.parse("le plugin « {plugin} », abonné à la fiche d'un événement"))
def without_repository(bench: Bench, plugin: str) -> None:
	bench.subscribe(plugin)


@given(parsers.parse("le plugin « {plugin} », dont le dépôt ne se construit pas, abonné à la fiche d'un événement"))
def broken_repository(bench: Bench, plugin: str) -> None:
	def fail(_connection: object) -> object:
		raise RuntimeError("table absente")

	bench.points.repository(plugin, fail)
	bench.subscribe(plugin)


@given(parsers.parse("le plugin « {plugin} », chargé dans « {executable} », qui déclare son dépôt"))
def loaded(bench: Bench, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, plugin: str, executable: str) -> None:
	@contextmanager
	def opened(_socket: Path, _name: str, role: database.Role) -> Iterator[str]:
		yield str(role)

	monkeypatch.setattr(database, "open_connection", opened)
	configuration: Any = SimpleNamespace(database=Database(tmp_path, "absente", "absente"))
	context = Context("1", executable, configuration, {}, {}, Live())
	manifest: Any = SimpleNamespace(name=plugin)
	subscribed = Plugin(manifest, tmp_path, context, bench.points)
	bench.openers[plugin] = subscribed.repository(lambda connection: f"{plugin} sur {connection}")


@given("un plugin qui ouvre son dépôt sur la base de test")
def on_test_database(bench: Bench, empty_database: Any, tmp_path: Path) -> None:
	socket, name = sample_database_parameters()
	configuration: Any = SimpleNamespace(database=Database(socket, name, "absente"))
	manifest: Any = SimpleNamespace(name="genres")
	context = Context("1", "Machin_interface", configuration, {}, {}, Live())
	bench.lines = Plugin(manifest, tmp_path, context, bench.points).repository(lambda connection: connection.execute)


WRITE = "INSERT INTO parameters (scope, name, public) VALUES ('essai', %s, '{}')"


@when("il écrit une ligne, puis ferme son dépôt")
def writes(bench: Bench) -> None:
	with bench.lines() as execute:
		execute(WRITE, ("premiere",))


@when("il écrit une autre ligne, puis une requête échoue")
def fails_after_writing(bench: Bench) -> None:
	with pytest.raises(Unreachable) as error, bench.lines() as execute:
		execute(WRITE, ("seconde",))
		execute("SELECT 1 / 0")
	bench.error = str(error.value)


@then("le plugin apprend l'erreur")
def learns_error(bench: Bench) -> None:
	assert bench.error != ""


@then("seule la première ligne est en base")
def only_first(empty_database: Any) -> None:
	assert empty_database.execute("SELECT name FROM parameters WHERE scope = 'essai'").fetchall() == [("premiere",)]


@given("une base injoignable")
def unreachable(monkeypatch: pytest.MonkeyPatch) -> None:
	"""La socket de la configuration n'existe pas."""
	monkeypatch.setattr(database, "open_connection", OPEN_CONNECTION)


@when(parsers.parse("« {plugin} » ouvre son dépôt"))
def opens_repository(bench: Bench, plugin: str) -> None:
	with bench.openers[plugin]() as repository:
		bench.opened = repository


@then(parsers.parse("il obtient le dépôt « {repository} »"))
def obtains(bench: Bench, repository: str) -> None:
	assert bench.opened == repository


@then(parsers.parse("« {plugin} » apprend que la base est injoignable en ouvrant son dépôt"))
def learns_unreachable(bench: Bench, plugin: str) -> None:
	with pytest.raises(Unreachable):
		opens_repository(bench, plugin)


@when(parsers.parse("la fiche d'un événement s'ouvre sur la connexion « {connection} »"))
def opens(bench: Bench, connection: str) -> None:
	bench.points.collect(POINT, {"parent": PARENT}, connection)


@when("la fiche d'un événement s'ouvre sans connexion")
def opens_without(bench: Bench) -> None:
	bench.points.collect(POINT, {"parent": PARENT})


@then(parsers.parse("« {plugin} » reçoit le dépôt « {repository} »"))
def receives_repository(bench: Bench, plugin: str, repository: str) -> None:
	assert bench.received[plugin]["repository"] == repository


@then(parsers.parse("sur la connexion « {connection} », la colonne de « {plugin} » se lit dans « {repository} »"))
def column_repository(bench: Bench, connection: str, plugin: str, repository: str) -> None:
	assert bench.points.access(plugin, connection) == repository


@then(parsers.parse("sur la connexion « {connection} », la colonne de « {plugin} » se lit sans la base"))
def column_alone(bench: Bench, connection: str, plugin: str) -> None:
	assert bench.points.access(plugin, connection) is None


@then(parsers.parse("« {plugin} » ne reçoit pas de connexion"))
def no_connection(bench: Bench, plugin: str) -> None:
	assert "connection" not in bench.received[plugin]


@then(parsers.parse("« {plugin} » ne reçoit ni dépôt ni connexion"))
def nothing(bench: Bench, plugin: str) -> None:
	assert bench.received[plugin] == {"parent": PARENT}


@then(parsers.parse("« {plugin} » reçoit aussi le parent de la fiche"))
def parent(bench: Bench, plugin: str) -> None:
	assert bench.received[plugin]["parent"] == PARENT


@then(parsers.parse("« {plugin} » n'est pas appelé"))
def not_called(bench: Bench, plugin: str) -> None:
	assert plugin not in bench.received
