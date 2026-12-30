"""Scénarios des pages, des routes d'API et des fichiers statiques des plugins dans Machin webserver
(https://github.com/dascritch/machincast/issues/588).

Le plugin « horloge » est imité par un abonné au point « intranet.extensions » d'un registre de points
(machincast.plugins.points.Points) ; les requêtes passent directement à l'application ASGI (tests.asgi_client), sur la
base de test, au rôle machincast_webserver, comme celles de tests/intranet/test_intranet_api.py, dont les étapes servent ici.
"""

import asyncio
import json
import logging
import re
import threading
from collections.abc import Mapping
from contextlib import nullcontext
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import Any

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from machincast.clock import FixedClock
from machincast.configuration import Intranet as Settings
from machincast.player.state import StateSocket
from machincast.plugins.points import Points
from machincast.shared.protocol import player_pb2 as contract
from machincast.webserver.api import ApiV1
from machincast.webserver.app import Intranet, Request
from machincast.webserver.extensions import (
	POINT,
	Endpoint,
	Extension,
	Extensions,
	HomeSection,
	Page,
	Tools,
	dto_schema,
)
from machincast.webserver.pages import Pages
from machincast.webserver.portal import Portal
from machincast.webserver.sessions import Session
from tests import webserver_ports
from tests.asgi_client import call
from tests.intranet.test_intranet_api import (
	Api,
	_answer,
	_json,
	_page,
	ask_with,
	ask_without,
	connect,
	failed,
	navigation,
	openapi_schema,
	redirected,
	status,
	templated,
	typed,
	valid_session,
)

scenarios("plugin_intranet.feature")

given(parsers.parse("une session valide de « {name} », de jeton « {value} »"), target_fixture="token")(valid_session)
when(parsers.parse("je demande à l'API « {request} », sans jeton"))(ask_without)
when(parsers.parse("je demande à l'API « {request} », avec le jeton « {value} »"))(ask_with)
then(parsers.re(r"l'API répond (?P<status>\d+)$"))(status)
then(parsers.parse("l'API répond {status:d}, avec l'erreur « {message} »"))(failed)
then(parsers.parse("l'API répond {status:d}, vers « {address} »"))(redirected)
then(parsers.parse("l'API répond {status:d}, de type « {kind} »"))(typed)
then(parsers.parse("l'API répond 200, une page « {title} » du gabarit de « {radio} », « {state} », pour « {user} »"))(
	templated
)
then(parsers.parse("le bandeau mène à « {address} » « {label} », la page en cours, et permet de se déconnecter"))(
	navigation
)
then(parsers.parse("l'API répond 200, un schéma OpenAPI 3.1 « {title} », de la version installée"))(openapi_schema)

TOKENS = {"regie": "jeton-de-regie", "invite": "jeton-d-invite"}


async def _clock(tools: Tools, request: Request) -> str:
	return f'<p id="horloge">pour {tools.session.user}</p>'


async def _settings(tools: Tools, request: Request) -> str:
	return "<p>Réglages de l'horloge</p>"


async def _ring(tools: Tools, request: Request) -> tuple[int, Any]:
	return 202, {"sonne": tools.session.user}


async def _asks(tools: Tools, request: Request) -> tuple[int, Any]:
	answer = await tools.ask(contract.Request(reread_grid=contract.RereadGrid(), id="demande"))
	return 409, {"error": answer.reason}


@dataclass(frozen=True)
class _SonnerDTO:
	"""La réponse de la route « sonner » du plugin horloge factice."""

	sonne: str


@dataclass(frozen=True)
class _DemanderDTO:
	"""La réponse de la route « demander » du plugin horloge factice."""

	error: str | None


def _horloge(static: Path) -> Extension:
	return Extension(
		pages=(
			Page("", "Horloge", _clock, navigation="Horloge", assets=("horloge.css", "horloge.js")),
			Page("reglages", "Réglages", _settings, role="actions"),
		),
		endpoints=(
			Endpoint(
				"post",
				"sonner",
				_ring,
				role="actions",
				summary="Fait sonner l'horloge",
				responses={"202": dto_schema(_SonnerDTO)},
			),
			Endpoint(
				"get",
				"demander",
				_asks,
				summary="Demande une action à Machin player",
				responses={"409": dto_schema(_DemanderDTO)},
			),
		),
		static=static,
		home=(
			HomeSection(_dial, assets=("cadran.css",)),
			HomeSection(_alarms, role="actions"),
		),
	)


async def _dial(tools: Tools, request: Request) -> str:
	return f'<section id="cadran"><h2>Cadran</h2><p>pour {tools.session.user}</p></section>'


async def _alarms(tools: Tools, request: Request) -> str:
	return '<section id="alarmes"><h2>Alarmes</h2></section>'


async def _broken(tools: Tools, request: Request) -> str:
	raise RuntimeError("cadran cassé")


@pytest.fixture
def socket_path(tmp_path: Path) -> Path:
	directory = tmp_path / "lecture"
	directory.mkdir(mode=0o700)
	return directory / "lecture.sock"


@pytest.fixture
def static(tmp_path: Path) -> Path:
	directory = tmp_path / "horloge" / "static"
	directory.mkdir(parents=True)
	(directory / "horloge.css").write_text(".horloge { color: red; }\n", encoding="utf-8")
	(directory / "horloge.js").write_text("// horloge\n", encoding="utf-8")
	(directory / "cadran.svg").write_text("<svg/>\n", encoding="utf-8")
	(directory / "notes.txt").write_text("rien\n", encoding="utf-8")
	(directory / ".cache.css").write_text("\n", encoding="utf-8")
	(tmp_path / "horloge" / "secret.css").write_text("\n", encoding="utf-8")
	(directory / "sous").mkdir()
	(directory / "sous" / "horloge.css").write_text("\n", encoding="utf-8")
	return directory


@pytest.fixture
def points(static: Path) -> Points:
	registry = Points()
	registry.subscribe("horloge", POINT, lambda data: _horloge(static))
	return registry


def _routes(socket_path: Path, points: Points) -> tuple[Extensions, dict[Any, Any]]:
	clock = FixedClock(datetime.fromisoformat("2026-11-20 10:00:00").astimezone())
	portal = Portal(Settings(enabled=True), webserver_ports.sessions(connect))
	grid_of = webserver_ports.grid_reader(connect, points)
	pages = Pages(portal, webserver_ports.antenna(connect), socket_path, "Radio Thune", clock, grid_of=grid_of)
	extensions = Extensions(portal, socket_path, "Radio Thune", points.collect(POINT), grid_of=grid_of)
	pages.navigation = extensions.navigation
	pages.home_sections = extensions.home
	api = ApiV1(
		portal,
		webserver_ports.catalogue(connect),
		webserver_ports.antenna(connect),
		socket_path,
		clock,
		grid_of=grid_of,
	)
	api.plugin_operations = extensions.operations
	routes = {
		**portal.routes(),
		**api.routes(),
		**pages.routes(),
		**extensions.api_routes(),
		**extensions.page_routes(),
	}
	return extensions, routes


@given(parsers.parse("l'intranet sur la base de test, avec le plugin « {name} »"), target_fixture="api")
def application(socket_path: Path, points: Points, name: str) -> Api:
	extensions, routes = _routes(socket_path, points)
	built = Api(Intranet(routes), socket_path, datetime.fromisoformat("2026-11-20 10:00:00").astimezone())
	built.extra["extensions"] = extensions
	return built


@given(parsers.parse("le plugin « {name} » qui répond « {value} » au point « {point} »"))
def chatty(points: Points, name: str, value: str, point: str) -> None:
	points.subscribe(name, point, lambda data: value)


@given(parsers.parse("le plugin « {name} » qui ajoute une page « {path} »"))
def lopsided(points: Points, name: str, path: str) -> None:
	extension = Extension(pages=(Page(path, "Évasion", _settings),))
	points.subscribe(name, POINT, lambda data: extension)


@when("Machin webserver rassemble les extensions des plugins", target_fixture="gathered")
def gather(api: Api, points: Points, caplog: pytest.LogCaptureFixture) -> dict[Any, Any]:
	caplog.set_level(logging.ERROR, logger="machincast.webserver.extensions")
	extensions = _routes(api.socket_path, points)[0]
	return {**extensions.api_routes(), **extensions.page_routes()}


@when(parsers.parse("le compte « {name} » envoie « {request} » depuis « {origin} »"))
def from_elsewhere(api: Api, name: str, request: str, origin: str) -> None:
	method, path = request.split(" ", 1)
	headers = {"authorization": f"Bearer {TOKENS[name]}", "origin": origin}
	api.answer = call(api.application, method, path, headers=headers)


@then(
	parsers.re(
		r"le schéma donne « (?P<method>[A-Z]+) (?P<path>[^»]+) », « (?P<summary>[^»]+) », du plugin « (?P<name>[^»]+) »,"
		r" pour les comptes « (?P<role>[^»]+) »"
	)
)
def plugin_operation(api: Api, method: str, path: str, summary: str, name: str, role: str) -> None:
	operation = _json(api)["paths"][path][method.lower()]
	assert operation["summary"] == summary
	assert operation["tags"] == [name]
	assert role in operation["description"], operation["description"]
	assert operation["x-machincast-role"] == "actions"


@then(parsers.parse("le schéma déclare pour « {operation} » une réponse « {code} » aux champs « {fields} »"))
def plugin_declared_schema(api: Api, operation: str, code: str, fields: str) -> None:
	method, path = operation.split(" ", 1)
	schema = _json(api)["paths"][path][method.lower()]["responses"][code]["content"]["application/json"]["schema"]
	assert set(schema["properties"]) == {fields}, schema
	assert schema["additionalProperties"] is False, schema


@then(parsers.parse("la page contient « {text} »"))
def contains(api: Api, text: str) -> None:
	assert text in _page(api), _page(api)


@then(parsers.parse("la page ne contient pas « {text} »"))
def lacks(api: Api, text: str) -> None:
	assert text not in _page(api)


@then(parsers.parse("la page charge la feuille de style « {sheet} » et le script « {script} »"))
def assets(api: Api, sheet: str, script: str) -> None:
	text = _page(api)
	assert f'<link rel="stylesheet" href="{sheet}">' in text
	assert f'<script src="{script}" defer></script>' in text
	assert "default-src 'self'" in str(_answer(api).header("content-security-policy"))


@then(parsers.parse("l'API répond {code:d}, avec le JSON « {value} »"))
def answered(api: Api, code: int, value: str) -> None:
	assert _answer(api).status == code, _answer(api).text()
	assert _json(api) == json.loads(value)


@then(parsers.parse("seules les routes du plugin « {name} » sont ajoutées"))
def only(gathered: Mapping[tuple[str, str], object], name: str) -> None:
	assert gathered != {}
	for _method, path in gathered:
		assert f"/plugins/{name}" in path, path


@given(parsers.parse("le plugin « {name} » qui ajoute à l'accueil une section en échec"))
def broken_section(points: Points, name: str) -> None:
	extension = Extension(home=(HomeSection(_broken),))
	points.subscribe(name, POINT, lambda data: extension)


@given("l'intranet, de nouveau, avec ses plugins", target_fixture="api")
def again(socket_path: Path, points: Points) -> Api:
	return application(socket_path, points, "horloge")


@then(parsers.re(r"l'accueil a, sous l'antenne en direct, les sections (?P<sections>« .+)$"))
def home_sections(api: Api, sections: str) -> None:
	text = _page(api)
	found = re.findall(r'<section id="([a-z]+)"><h2>', text)
	assert found == re.findall(r"« ([^»]+) »", sections), found
	for each in found:
		assert text.index('id="direct"') < text.index(f'<section id="{each}">')


# ─── Les outils d'une route ────────────────────────────────


def _tools() -> Tools:
	grid_of = webserver_ports.grid_reader(connect, Points())
	return Tools(Session(1, "regie", "actions", "valid", None), Path("absente"), grid_of)


@when("la route d'un plugin lit son dépôt", target_fixture="read_in")
def reads_repository() -> tuple[str, int]:
	"""Ce que rend le dépôt, et le fil qui l'a lu."""
	return asyncio.run(
		_tools().repository(lambda: nullcontext("les alarmes"), lambda found: (found, threading.get_ident()))
	)


@then("elle reçoit ce qu'il rend, lu hors du fil du serveur")
def read_apart(read_in: tuple[str, int]) -> None:
	assert read_in[0] == "les alarmes"
	assert read_in[1] != threading.get_ident()


@given(parsers.parse("l'émission « {name} », demain à midi"), target_fixture="tomorrow")
def show_tomorrow(empty_database: Any, name: str) -> date:
	noon = datetime.combine(date.today() + timedelta(days=1), time(12)).astimezone()
	empty_database.execute(
		"INSERT INTO events (internal_name, priority, starts_at, ends_at) VALUES (%s, 'show', %s, %s)",
		(name, noon, noon + timedelta(hours=1)),
	)
	return noon.date()


@when("la route d'un plugin demande l'agenda à partir de demain", target_fixture="agenda")
def asks_agenda(tomorrow: date) -> list[dict[str, Any]]:
	return asyncio.run(_tools().agenda(tomorrow))


@then(parsers.parse("l'agenda a « {name} »"))
def agenda_has(agenda: list[dict[str, Any]], name: str) -> None:
	assert name in str(agenda)


def test_ask_d_un_compte_consult_n_envoie_rien_sur_la_socket(socket_path: Path) -> None:
	state = StateSocket(socket_path)
	state.open_()
	try:
		tools = Tools(
			Session(1, "invite", "consult", "valid", None),
			socket_path,
			webserver_ports.grid_reader(connect, Points()),
		)
		answer = asyncio.run(tools.ask(contract.Request(reread_grid=contract.RereadGrid(), id="a1")))
		assert answer.outcome == "refused"
		assert state.requests() == []
	finally:
		state.shut_down()
