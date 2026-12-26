"""Scénarios du dépôt d'un plugin, construit par le cœur (https://github.com/dascritch/machincast/issues/925).

Sans base ni PostgreSQL : la connexion est un simple nom, que le dépôt reprend dans le sien.
"""

from collections.abc import Mapping
from typing import Any

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from machincast.plugins.points import Points

scenarios("plugin_repository.feature")

POINT = "interface.event_card"
PARENT = "la fiche"


class Bench:
	"""Le registre, et ce que chaque plugin a reçu."""

	def __init__(self) -> None:
		self.points = Points()
		self.received: dict[str, Mapping[str, Any]] = {}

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


@when(parsers.parse("la fiche d'un événement s'ouvre sur la connexion « {connection} »"))
def opens(bench: Bench, connection: str) -> None:
	bench.points.collect(POINT, {"parent": PARENT}, connection)


@when("la fiche d'un événement s'ouvre sans connexion")
def opens_without(bench: Bench) -> None:
	bench.points.collect(POINT, {"parent": PARENT})


@then(parsers.parse("« {plugin} » reçoit le dépôt « {repository} »"))
def receives_repository(bench: Bench, plugin: str, repository: str) -> None:
	assert bench.received[plugin]["repository"] == repository


@then(parsers.parse("« {plugin} » reçoit la connexion « {connection} »"))
def receives_connection(bench: Bench, plugin: str, connection: str) -> None:
	assert bench.received[plugin]["connection"] == connection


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
