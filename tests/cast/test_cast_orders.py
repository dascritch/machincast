"""Scénarios des ordres de l'interface à Machin cast (https://github.com/dascritch/machincast/issues/1153), sur une vraie
socket."""

import contextlib
import json
import socket
import stat
import threading
from collections.abc import Iterator, Mapping
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from machincast import service
from machincast.cast import orders
from machincast.plugins.points import Points
from machincast.shared import cast_orders
from machincast.shared.protocol import cast_pb2 as contract
from tests.plugin_steps import mutable

scenarios("cast_orders.feature")

WAITING = 5.0


@dataclass
class Post:
	"""Machin cast, réduit à ses ordres, et ce que l'interface en a reçu."""

	state_socket: Path
	points: Points = field(default_factory=Points)
	open_desk: contextlib.ExitStack[None] = field(default_factory=contextlib.ExitStack)
	answer: str | None = None
	refusal: str | None = None
	received: Mapping[str, Any] = field(default_factory=dict)
	"""Ce que le plugin a reçu en dernier."""
	slow: threading.Event = field(default_factory=threading.Event)
	first: Future[dict[str, Any]] | None = None

	@property
	def socket(self) -> Path:
		return cast_orders.address(self.state_socket)

	def start(self, state_socket: Path) -> None:
		self.open_desk.close()
		self.state_socket = state_socket
		self.open_desk.enter_context(orders.desk(state_socket, self.points))


@pytest.fixture
def post(tmp_path: Path) -> Iterator[Post]:
	found = Post(tmp_path / "etat.sock")
	yield found
	found.slow.set()
	found.open_desk.close()


@given("Machin cast, qui reçoit les ordres")
def desk_open(post: Post) -> None:
	post.start(post.state_socket)


@given("un plugin « facteur », qui rend la lettre qu'il reçoit")
def postman(post: Post) -> None:
	def carry(data: Mapping[str, Any]) -> dict[str, str]:
		post.received = data
		content = json.loads(data["content"])
		if content["lettre"] == "rien":
			raise LookupError("pas de lettre")
		if content["lettre"] == "lente":
			post.slow.wait(WAITING)
		return {"lettre": f"{content['lettre']}, portée"}

	post.points.subscribe("facteur", orders.POINT, carry)


@given("un premier ordre, que le plugin n'a pas fini de suivre")
def slow_order(post: Post, request: pytest.FixtureRequest) -> None:
	executor = ThreadPoolExecutor(1)
	request.addfinalizer(executor.shutdown)
	post.first = executor.submit(cast_orders.ask, post.state_socket, "facteur", {"lettre": "lente"}, WAITING)


@when(parsers.parse("j'ordonne à « {plugin} » de porter « {letter} »"))
def orders_a_letter(post: Post, plugin: str, letter: str) -> None:
	post.answer, post.refusal = None, None
	try:
		post.answer = cast_orders.ask(post.state_socket, plugin, {"lettre": letter}, WAITING)["lettre"]
	except cast_orders.NotDone as error:
		post.refusal = str(error)


@when(parsers.parse("j'ordonne à « facteur » de porter {count:d} lettres « {letter} »"))
def orders_a_long_letter(post: Post, count: int, letter: str) -> None:
	orders_a_letter(post, "facteur", letter * count)


@when("des octets illisibles arrivent sur la socket des ordres")
def garbage(post: Post) -> None:
	with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
		client.settimeout(WAITING)
		client.connect(str(post.socket))
		client.sendall(b"\x02\xff\xff")
		received = cast_orders.message(client)
	assert received is not None
	post.refusal = contract.Answer.FromString(received).error


@when("Machin cast s'arrête")
def stops(post: Post) -> None:
	post.open_desk.close()


@when("Machin cast est tué, puis relancé")
def killed(post: Post) -> None:
	"""Tué, il laisse sa socket, que personne n'écoute plus."""
	post.open_desk.close()
	with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as left:
		left.bind(str(post.socket))
	assert post.socket.is_socket()
	post.start(post.state_socket)


@when("Machin cast est relancé dans le répertoire du service")
def in_service(post: Post, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	runtime = tmp_path / "run"
	runtime.mkdir()
	monkeypatch.setenv(service.RUNTIME_ENVIRONMENT, str(runtime))
	post.start(runtime / "etat.sock")


@when("Machin cast est relancé où il ne peut pas ouvrir sa socket")
def nowhere(post: Post, tmp_path: Path) -> None:
	(tmp_path / "ici").mkdir()
	(tmp_path / "ici" / cast_orders.SOCKET).mkdir()
	post.start(tmp_path / "ici" / "etat.sock")


@then(parsers.parse("la réponse est « {letter} »"))
def answered(post: Post, letter: str) -> None:
	assert (post.answer, post.refusal) == (letter, None)


@then(parsers.parse("la réponse a {count:d} caractères"))
def answered_length(post: Post, count: int) -> None:
	assert (post.answer is not None) and (len(post.answer) == count)


@then(parsers.parse("l'ordre n'est pas suivi : « {reason} »"))
def refused(post: Post, reason: str) -> None:
	assert (post.refusal is not None) and (post.refusal.startswith(reason)), post.refusal


@then("rien de ce que le plugin a reçu ne peut être changé")
def order_frozen(post: Post) -> None:
	assert (post.received != {}) and (mutable(post.received, "ordre") == [])


@then("le premier ordre est suivi à son tour")
def first_done(post: Post) -> None:
	assert post.first is not None
	assert not post.first.done()
	post.slow.set()
	assert post.first.result(WAITING) == {"lettre": "lente, portée"}


@then("la socket des ordres a disparu")
def gone(post: Post) -> None:
	assert not post.socket.exists()


@then(parsers.parse("la socket des ordres est au mode « {mode} »"))
def socket_mode(post: Post, mode: str) -> None:
	assert f"{stat.S_IMODE(post.socket.stat().st_mode):o}" == mode


@then(parsers.parse("il continue, et le journal dit « {text} »"))
def goes_on(caplog: pytest.LogCaptureFixture, text: str) -> None:
	assert [record for record in caplog.records if record.getMessage().startswith(text)] != []
