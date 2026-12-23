"""Scénarios du plugin virtuel « web_space » (https://github.com/dascritch/machincast/issues/374).

Machin webserver démarre sur la base de test, au rôle machincast_webserver ; les requêtes passent directement à
l'application ASGI (tests.asgi_client). Une page sans session est servie par une redirection vers la connexion.
"""

import dataclasses
import json
import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest
from pytest_bdd import given, parsers, scenarios, then, when
from tests.asgi_client import call
from tests.database_fixtures import configuration_test
from tests.intranet.test_intranet_api import Connection, valid_session

from machincast import plugins
from machincast.configuration import Configuration, Plugins
from machincast.plugins.manifest import read
from machincast.webserver.__main__ import application
from machincast.webserver.app import Intranet, Request
from machincast.webserver.extensions import POINT, Endpoint, Extension, Page, Tools

PLUGIN = Path(__file__).resolve().parents[1]

scenarios(str(PLUGIN / "tests" / "features" / "web_space.feature"))

NAME = re.compile(r"« ([^»]+) »")


@dataclass
class Station:
	"""Le poste où Machin webserver démarrera."""

	enabled: list[str] = field(default_factory=list)
	reachable: bool = True
	"""Sa base de production répond."""
	extensions: dict[str, Extension] = field(default_factory=dict)
	"""Ce que ses autres plugins ajoutent à l'intranet, par leur nom."""


@pytest.fixture(autouse=True)
def forgotten_plugins() -> Iterator[None]:
	yield
	plugins.active().points.close()


@pytest.fixture
def station() -> Station:
	return Station()


@given(parsers.re(r"les plugins activés (?P<names>«.+)"))
def enabled_plugins(station: Station, names: str) -> None:
	station.enabled.extend(NAME.findall(names))


def _account(empty_database: Connection, name: str) -> None:
	empty_database.execute("INSERT INTO api_users (name, password_hash) VALUES (%s, 'scrypt$essai')", (name,))


@given("une connexion déjà faite par le navigateur")
def browser(empty_database: Connection) -> None:
	_account(empty_database, "marie")
	valid_session(empty_database, "marie", "jeton-du-navigateur")


@given(parsers.parse("une session valide de « {name} », de jeton « {value} »"))
def session(empty_database: Connection, name: str, value: str) -> None:
	_account(empty_database, name)
	valid_session(empty_database, name, value)


@given("une base de production qui ne répond pas")
def unreachable(station: Station) -> None:
	station.reachable = False


async def _page(_tools: Tools, _request: Request) -> str:
	return "<p>Il est l'heure.</p>"


async def _hour(_tools: Tools, _request: Request) -> tuple[int, Any]:
	return 200, {"heure": 9}


@given(parsers.parse("le plugin « {name} », qui ajoute une page, un fichier statique et une route d'API"))
def extended(station: Station, tmp_path: Path, name: str) -> None:
	(tmp_path / f"{name}.css").write_text("\n", encoding="utf-8")
	station.extensions[name] = Extension(
		pages=(Page("", "Horloge", _page),), endpoints=(Endpoint("GET", "heure", _hour),), static=tmp_path
	)


@when("Machin webserver démarre", target_fixture="served")
def start(empty_database: Connection, station: Station) -> Intranet:
	"""La base de test tient lieu de base de production, le temps du scénario ; celle de la configuration des tests
	n'existe pas."""
	loaded: Configuration = configuration_test()
	database = loaded.database
	if station.reachable:
		database = dataclasses.replace(database, production=database.test)
	configured = dataclasses.replace(
		loaded, plugins=Plugins(enabled=tuple(station.enabled), directory=None, settings={}), database=database
	)
	active = plugins.load(configured, "Machin_webserver")
	for name, extension in station.extensions.items():
		active.points.subscribe(name, POINT, lambda _data, added=extension: added)
	return application(configured, active.names())


@then(parsers.parse("la page « {path} » est servie"))
def served_page(served: Intranet, path: str) -> None:
	assert call(served, "GET", path).status != 404


@then(parsers.parse("la page « {path} » n'est pas servie"))
def not_served(served: Intranet, path: str) -> None:
	assert call(served, "GET", path).status == 404


@then(parsers.parse("la route « {path} » répond « {value} » au jeton « {token} »"))
def answers(served: Intranet, path: str, value: str, token: str) -> None:
	answer = call(served, "GET", path, headers={"authorization": f"Bearer {token}"})
	assert (answer.status, json.loads(answer.text())) == (200, json.loads(value))


@then(parsers.parse("le manifest du plugin « {name} » est virtuel et demande « {other} »"))
def virtual(name: str, other: str) -> None:
	manifest = read(PLUGIN)
	assert (manifest.name, manifest.virtual, list(manifest.requires.plugins)) == (name, True, [other])
