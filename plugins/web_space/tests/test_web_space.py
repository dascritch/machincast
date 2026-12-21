"""Scénarios du plugin virtuel « web_space » (https://github.com/dascritch/machincast/issues/374).

Machin webserver démarre sur la base de test, au rôle machincast_webserver ; les requêtes passent directement à
l'application ASGI (tests.asgi_client). Une page sans session est servie par une redirection vers la connexion.
"""

import dataclasses
import re
from collections.abc import Iterator
from pathlib import Path

import pytest
from pytest_bdd import given, parsers, scenarios, then, when
from tests.asgi_client import call
from tests.database_fixtures import configuration_test

from machincast import plugins
from machincast.configuration import Configuration, Plugins
from machincast.plugins.manifest import read
from machincast.webserver.__main__ import application
from machincast.webserver.app import Intranet

PLUGIN = Path(__file__).resolve().parents[1]

scenarios(str(PLUGIN / "tests" / "features" / "web_space.feature"))

NAME = re.compile(r"« ([^»]+) »")


@pytest.fixture(autouse=True)
def forgotten_plugins() -> Iterator[None]:
	yield
	plugins.active().points.close()


@pytest.fixture
def enabled() -> list[str]:
	return []


@given(parsers.re(r"les plugins activés (?P<names>«.+)"))
def enabled_plugins(enabled: list[str], names: str) -> None:
	enabled.extend(NAME.findall(names))


def _user(empty_database: object, session_origin: str) -> None:
	line = empty_database.execute(  # type: ignore[attr-defined]
		"INSERT INTO api_users (name, password_hash) VALUES ('marie', 'scrypt$essai') RETURNING id"
	).fetchone()
	empty_database.execute(  # type: ignore[attr-defined]
		"INSERT INTO api_sessions (user_id, token_hash, origin, validate_before)"
		" VALUES (%s, %s, %s, now() + interval '1 hour')",
		(line[0], "0" * 64, session_origin),
	)


@given("une connexion déjà faite par le navigateur")
def browser(empty_database: object) -> None:
	_user(empty_database, "intranet")


@given("une session de l'interface")
def interface_session(empty_database: object) -> None:
	_user(empty_database, "interface")


@when("Machin webserver démarre", target_fixture="served")
def start(empty_database: object, enabled: list[str]) -> Intranet:
	"""La base de test tient lieu de base de production, le temps du scénario."""
	loaded: Configuration = configuration_test()
	configured = dataclasses.replace(
		loaded,
		plugins=Plugins(enabled=tuple(enabled), directory=None, settings={}),
		database=dataclasses.replace(loaded.database, production=loaded.database.test),
	)
	plugins.load(configured, "Machin_webserver")
	return application(configured)


@then(parsers.parse("la page « {path} » est servie"))
def served_page(served: Intranet, path: str) -> None:
	assert call(served, "GET", path).status != 404


@then(parsers.parse("la page « {path} » n'est pas servie"))
def not_served(served: Intranet, path: str) -> None:
	assert call(served, "GET", path).status == 404


@then(parsers.parse("le manifest du plugin « {name} » est virtuel et demande « {other} »"))
def virtual(name: str, other: str) -> None:
	manifest = read(PLUGIN)
	assert (manifest.name, manifest.virtual, list(manifest.requires.plugins)) == (name, True, [other])
