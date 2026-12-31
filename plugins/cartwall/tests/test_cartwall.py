"""Scénarios du cartouchier dans Machin webserver (https://github.com/dascritch/machincast/issues/512).

Les requêtes passent directement à l'application ASGI de l'intranet (tests.asgi_client), avec le cartouchier ajouté
par son Extension, sur la base de test, au rôle machincast_webserver. Les règles (cartwall_rules.feature,
https://github.com/dascritch/machincast/issues/912) appellent ses routes sur des boutons en mémoire. Machin player est
imité par FakePlayer.
"""

import asyncio
import html
import json
import re
import socket
import threading
from collections.abc import Iterator
from contextlib import nullcontext
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

import machincast_cartwall
import pytest
from google.protobuf import json_format
from machincast_cartwall import intranet
from pytest_bdd import given, parsers, scenarios, then, when
from tests import webserver_ports
from tests.api_validation import faults_of
from tests.asgi_client import call
from tests.intranet.test_intranet_api import (
	Api,
	_answer,
	_json,
	_page,
	ask_with,
	connect,
	failed,
	navigation,
	status,
	templated,
	valid_session,
)
from tests.plugins.test_plugin_intranet import assets
from tests.published import published

from conftest import PLUGIN, Stage, plugin
from machincast.clock import FixedClock
from machincast.configuration import Intranet as Settings
from machincast.plugins import schema
from machincast.plugins.manifest import read
from machincast.plugins.points import Points
from machincast.shared.protocol import player_pb2 as contract
from machincast.shared.protocol.framing import Frames, framed
from machincast.webserver.app import Intranet, Request
from machincast.webserver.extensions import POINT, Extensions, Tools
from machincast.webserver.pages import Pages
from machincast.webserver.portal import Portal
from machincast.webserver.sessions import Session

scenarios(
	str(PLUGIN / "tests" / "features" / "cartwall.feature"),
	str(PLUGIN / "tests" / "features" / "cartwall_rules.feature"),
)

NOW = datetime.fromisoformat("2026-11-20 10:00:00").astimezone()

given(parsers.parse("une session valide de « {name} », de jeton « {value} »"), target_fixture="token")(valid_session)
when(parsers.parse("je demande à l'API « {request} », avec le jeton « {value} »"))(ask_with)
then(parsers.re(r"l'API répond (?P<status>\d+)$"))(status)
then(parsers.parse("l'API répond {status:d}, avec l'erreur « {message} »"))(failed)
then(parsers.parse("l'API répond 200, une page « {title} » du gabarit de « {radio} », « {state} », pour « {user} »"))(
	templated
)
then(parsers.parse("le bandeau mène à « {address} » « {label} », la page en cours, et permet de se déconnecter"))(
	navigation
)
then(parsers.parse("la page charge la feuille de style « {sheet} » et le script « {script} »"))(assets)


# ─── Machin player imité ───────────────────────────────────


@dataclass
class FakePlayer:
	"""Une socket de l'intranet qui publie un état, retient les demandes, et y répond : faites, ou refusées."""

	path: Path
	state: contract.State
	refusal: str | None = None
	silent: bool = False
	received: list[contract.Request] = field(default_factory=list)
	server: socket.socket | None = None

	def start(self) -> None:
		self.server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
		self.server.bind(str(self.path))
		self.server.listen()
		threading.Thread(target=self._serve, daemon=True).start()

	def _serve(self) -> None:
		assert self.server is not None
		while True:
			try:
				client, _address = self.server.accept()
			except OSError:
				return
			with client:
				self._talk(client)

	def _talk(self, client: socket.socket) -> None:
		client.sendall(framed(contract.Publication(state=self.state)))
		client.settimeout(0.3)
		frames = Frames(4096)
		found: list[bytes] = []
		try:
			while found == []:
				chunk = client.recv(65536)
				if chunk == b"":
					return
				found = list(frames.feed(chunk))
		except OSError:
			return
		asked = contract.Request.FromString(found[0])
		self.received.append(asked)
		if self.silent:
			return
		reply = contract.Reply(request_id=asked.id, done=self.refusal is None, reason=self.refusal)
		client.sendall(framed(contract.Publication(reply=reply)))

	def stop(self) -> None:
		if self.server is not None:
			self.server.close()


def _state(*, following: bool) -> contract.State:
	sound = {"sound_id": 1, "type": "file", "artist": "Les Gaufres", "title": "Café à minuit", "duration": 180.0}
	state: dict[str, Any] = {
		"state": "playing",
		"current": {
			**sound,
			"public_text": "Radio Thune",
			"position": 12.5,
			"estimated_end": "2026-11-20T10:02:47+01:00",
		},
		"next": {**sound, "title": "Spot", "estimated_start": "2026-11-20T10:02:47+01:00"},
		"upcoming": [],
		"next_event": None,
	}
	if following:
		state["next_event"] = {
			"id": 12,
			"name": "Journal",
			"priority": "show",
			"start": "2026-11-20 12:00",
			"end": None,
		}
	return published(state)


@pytest.fixture
def socket_path(tmp_path: Path) -> Path:
	directory = tmp_path / "lecture"
	directory.mkdir(mode=0o700)
	return directory / "intranet.sock"


@pytest.fixture
def player(socket_path: Path) -> Iterator[FakePlayer]:
	fake = FakePlayer(socket_path, _state(following=True))
	fake.start()
	yield fake
	fake.stop()


@given(parsers.parse("Machin player, qui publie l'événement suivant « {event} » et fait les demandes"))
def publishing(player: FakePlayer, event: str) -> None:
	assert player.state.next_event.id == int(event)


@given(parsers.parse("Machin player, qui refuse les demandes parce que « {reason} »"))
def refusing(player: FakePlayer, reason: str) -> None:
	player.refusal = reason


@given("Machin player, qui ne répond pas")
def silent(player: FakePlayer) -> None:
	player.silent = True


@given("Machin player, qui ne publie pas d'événement suivant")
def without_following(player: FakePlayer) -> None:
	player.state = _state(following=False)


@given("l'intranet avec le cartouchier", target_fixture="api")
def application(socket_path: Path, player: FakePlayer) -> Api:
	clock = FixedClock(NOW)
	points = Points()
	machincast_cartwall.register(plugin("Machin_webserver", points))
	portal = Portal(Settings(enabled=True), webserver_ports.sessions(connect))
	grid_of = webserver_ports.grid_reader(connect, points)
	pages = Pages(portal, webserver_ports.antenna(connect), socket_path, "Radio Thune", clock, grid_of=grid_of)
	extensions = Extensions(portal, socket_path, "Radio Thune", points.collect(POINT), grid_of=grid_of)
	pages.navigation = extensions.navigation
	pages.home_sections = extensions.home
	routes = {**portal.routes(), **pages.routes(), **extensions.api_routes(), **extensions.page_routes()}
	return Api(Intranet(routes), socket_path, NOW)


# ─── La base ───────────────────────────────────────────────


@given(parsers.parse("les boutons de « {user} » retirés"))
def removed(stage: Stage, user: str) -> None:
	with stage.opener("Machin_interface")() as repository:
		for button in repository.buttons_of(user):
			repository.remove(button.id)


# ─── La page ───────────────────────────────────────────────


@then(parsers.parse("la page a l'antenne en direct, puis la section « {title} »"))
def live_then_section(api: Api, title: str) -> None:
	text = _page(api)
	assert 'id="direct"' in text
	assert text.index('id="direct"') < text.index('<section id="cartouchier"'), text
	assert f"<h2>{title}</h2>" in text


@then(parsers.parse("la page donne au script le texte d'une demande sans réponse, « {text} »"))
def unknown_text(api: Api, text: str) -> None:
	assert f'data-inconnue="{text}"' in html.unescape(_page(api))
	assert "antenne avant" not in (intranet.STATIC / "cartwall.js").read_text(encoding="utf-8"), (
		"un texte du script ne se traduit pas"
	)


@then(parsers.parse("le bandeau n'a pas d'entrée « {label} »"))
def no_entry(api: Api, label: str) -> None:
	assert f">{label}</a>" not in _page(api)


@then(parsers.parse("la page n'a pas de section « {title} », ni ses fichiers"))
def no_section(api: Api, title: str) -> None:
	text = _page(api)
	assert ('id="cartouchier"' not in text) and (f"<h2>{title}</h2>" not in text)
	assert "/plugins/cartwall/static/" not in text


def _buttons(api: Api) -> list[tuple[str, str, bool]]:
	found = []
	for match in re.finditer(
		r'<button type="button" class="carte" data-bouton="\d+" data-couleur="(?P<colour>[^"]+)"[^>]*?'
		r"(?P<disabled> disabled)?>(?P<label>[^<]+)</button>",
		_page(api),
	):
		found.append((match["label"], match["colour"], match["disabled"] is not None))
	return found


@then(parsers.re(r"la page a les boutons (?P<listed>« .+)$"))
def coloured(api: Api, listed: str) -> None:
	expected = []
	for label, colour in re.findall(r"« ([^»]+) » (#[0-9a-f]{6})", listed):
		expected.append((label, colour, False))
	assert _buttons(api) == expected


@then(parsers.re(r"la page a les boutons grisés (?P<listed>« .+)$"))
def greyed(api: Api, listed: str) -> None:
	labels = []
	for label, _colour, disabled in _buttons(api):
		assert disabled
		labels.append(label)
	assert labels == re.findall(r"« ([^»]+) »", listed)


@then(parsers.parse("la page dit « {text} »"))
def says(api: Api, text: str) -> None:
	# Une traduction du gabarit est sûre : Jinja2 la garde telle quelle, apostrophe comprise.
	assert f'<p class="discret">{text}</p>' in _page(api), _page(api)


# ─── L'API ─────────────────────────────────────────────────


@then("l'API donne les boutons :")
def listed(api: Api, datatable: list[list[str]]) -> None:
	assert _answer(api).status == 200
	found = []
	for button in _json(api)["buttons"]:
		found.append(
			[
				button["label"],
				button["action"],
				(button["target"]) or (""),
				(button["blank"]) or (""),
				{True: "oui", False: "non"}[button["usable"]],
			]
		)
	expected = []
	for row in datatable[1:]:
		cells = []
		for cell in row:
			cells.append(cell.strip())
		expected.append(cells)
	assert found == expected


def _identifier(stage: Stage, user: str, label: str) -> int:
	with stage.opener("Machin_webserver")() as repository:
		(found,) = [button.id for button in repository.buttons_of(user) if button.label == label]
	return found


def _press(api: Api, body: str, token: str) -> None:
	api.answer = call(
		api.application,
		"POST",
		"/api/v1/plugins/cartwall/press",
		headers={"authorization": f"Bearer {token}", "content-type": "application/json"},
		body=body.encode(),
	)


@when(
	parsers.re(
		r"j'appuie sur le bouton « (?P<label>[^»]+) »(?: de « (?P<user>[^»]+) »)?, avec le jeton « (?P<token>[^»]+) »"
	)
)
def press(api: Api, stage: Stage, label: str, user: str | None, token: str) -> None:
	_press(
		api,
		json.dumps({"button": _identifier(stage, (user) or ("regie"), label), "request_id": "demande-1"}),
		token,
	)


@then("l'API répond 200, faite")
def done(api: Api) -> None:
	assert (_answer(api).status, _json(api)) == (200, {"outcome": "done"}), _answer(api).text()


@then(
	parsers.re(
		r"Machin player a reçu, de « (?P<user>[^»]+) »(?:, d'identifiant « (?P<identifier>[^»]+) »)?, la demande « (?P<request>.+) »$"
	)
)
def received(player: FakePlayer, user: str, identifier: str | None, request: str) -> None:
	(asked,) = player.received
	assert asked.user == user
	if identifier is not None:
		assert asked.id == identifier
	asked.ClearField("user")
	asked.ClearField("id")
	assert asked == json_format.Parse(request, contract.Request())


@then("Machin player n'a reçu aucune demande")
def nothing_received(player: FakePlayer) -> None:
	assert player.received == []


# ─── Les règles, sur des boutons en mémoire ────────────────


@dataclass
class Asked:
	"""La dernière réponse d'une route du plugin."""

	status: int = 0
	value: dict[str, Any] = field(default_factory=dict)


@pytest.fixture
def asked() -> Asked:
	return Asked()


def _never(*_values: object) -> Any:
	raise AssertionError("le plugin ne prend pas la connexion de l'intranet")


def _call(asked: Asked, stage: Stage, player: FakePlayer, user: str, route: tuple[str, bytes]) -> None:
	"""Appelle la route du plugin à ce chemin, avec ce corps, dans une session du compte."""
	path, body = route
	(endpoint,) = [each for each in intranet.extension(stage.memory.opened).endpoints if each.path == path]
	tools = Tools(Session(1, user, "actions", "valid", None), player.path, _never)
	request = Request(endpoint.method, f"/api/v1/plugins/cartwall/{path}", body=body)
	asked.status, asked.value = asyncio.run(endpoint.handle(tools, request))


@when(parsers.parse("« {user} » lit ses boutons"))
def reads(asked: Asked, stage: Stage, player: FakePlayer, user: str) -> None:
	_call(asked, stage, player, user, ("buttons", b""))


@when(parsers.re(r"« (?P<user>[^»]+) » appuie sur « (?P<label>[^»]+) »(?: de « (?P<owner>[^»]+) »)?$"))
def presses(asked: Asked, stage: Stage, player: FakePlayer, user: str, label: str, owner: str | None) -> None:
	button = _identifier(stage, (owner) or (user), label)
	_call(asked, stage, player, user, ("press", json.dumps({"button": button, "request_id": "demande-1"}).encode()))


@when(parsers.parse("« {user} » envoie « {body} »"))
def sends(asked: Asked, stage: Stage, player: FakePlayer, user: str, body: str) -> None:
	_call(asked, stage, player, user, ("press", body.encode()))


@then(
	parsers.re(
		r"son bouton « (?P<label>[^»]+) » (?:est utilisable|n'est pas utilisable, parce que « (?P<reason>.+) »)$"
	)
)
def usable(asked: Asked, label: str, reason: str | None) -> None:
	(button,) = [each for each in asked.value["buttons"] if each["label"] == label]
	assert (button["usable"], button["reason"]) == (reason is None, reason)


@then("c'est fait")
def is_done(asked: Asked) -> None:
	assert (asked.status, asked.value) == (200, {"outcome": "done"})


@then(parsers.parse("c'est refusé, 409, parce que « {reason} »"))
def is_refused(asked: Asked, reason: str) -> None:
	assert (asked.status, asked.value) == (409, {"outcome": "refused", "reason": reason})


@then(parsers.parse("l'issue est inconnue, 504 : « {reason} »"))
def is_unknown(asked: Asked, reason: str) -> None:
	assert (asked.status, asked.value) == (504, {"outcome": "unknown", "reason": reason})


@then(parsers.parse("c'est une erreur, {status:d} : « {message} »"))
def is_error(asked: Asked, status: int, message: str) -> None:
	assert (asked.status, asked.value) == (status, {"error": message})


@then(parsers.parse("la réponse répond au schéma déclaré de la route « {path} »"))
def declared_schema(api: Api, path: str) -> None:
	extension = intranet.extension(lambda: nullcontext(None))
	declared = None
	for endpoint in extension.endpoints:
		if endpoint.path == path:
			declared = endpoint.responses
	assert declared is not None
	schema = declared[str(_answer(api).status)]
	faults = faults_of(_json(api), schema, {"components": {"schemas": {}}})
	assert faults == [], faults


# ─── Le plugin ─────────────────────────────────────────────


@pytest.fixture
def registered() -> list[Points]:
	return []


@when(parsers.parse("le cartouchier s'enregistre dans « {executable} »"))
def register(registered: list[Points], executable: str) -> None:
	registered.append(Points())
	machincast_cartwall.register(plugin(executable, registered[-1]))


@then(parsers.parse("il s'abonne seulement à « {point} »"))
def subscribed(registered: list[Points], point: str) -> None:
	points = registered[-1]
	assert [each for each in points.declared() if points.subscribers(each) != []] == [point]


@then("les migrations du cartouchier n'ont aucun problème")
def no_problem() -> None:
	assert schema.problems(PLUGIN, read(PLUGIN)) == []
