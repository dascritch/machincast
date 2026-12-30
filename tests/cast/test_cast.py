"""Scénarios de Machin cast (https://github.com/dascritch/machincast/issues/1120).

Ce que l'antenne devient se vérifie sans socket ni attente : les états du contrat, et une horloge que le scénario avance.
Le programme se vérifie dans un fil, sur une vraie socket d'état de Machin player.
"""

import logging
import socket
import threading
import time
from collections.abc import Iterator, Mapping
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from machincast.cast import follow, link
from machincast.cast.antenna import Antenna
from machincast.cast.silence import Ear, Silence
from machincast.clock import FixedClock
from machincast.configuration import Audio, Configuration, load
from machincast.player.state import StateSocket
from machincast.plugins import Live
from machincast.plugins.cast import Event, Sound
from machincast.plugins.points import Points
from machincast.shared.protocol import player_pb2 as contract
from tests.database_fixtures import CONFIGURATION_TEST
from tests.doubles.levels import InMemoryLevels
from tests.plugin_steps import Recorder, core_points, mutable

scenarios("cast.feature")

WAITING = 5.0
"""Secondes laissées au programme."""
NOON = datetime(2026, 12, 26, 12, tzinfo=UTC)
SOUNDS = {"Café à minuit": 12, "Matin clair": 13}
EVENTS = {"Matinale": 3, "Nuit blanche": 4}


@dataclass
class Air:
	"""L'antenne que le scénario raconte à Machin cast."""

	recorder: Recorder
	points: Points
	directory: Path
	clock: FixedClock = field(default_factory=lambda: FixedClock(NOON))
	state: contract.State = field(default_factory=contract.State)
	player: StateSocket | None = None
	stopping: threading.Event = field(default_factory=threading.Event)
	outdated: threading.Event = field(default_factory=threading.Event)
	running: Future[int] | None = None
	code: int | None = None

	def __post_init__(self) -> None:
		self.antenna = Antenna(self.points.notify)

	def follow(self) -> None:
		self.antenna.follow(self.state, self.clock.now())
		_settle(self.points)

	@property
	def socket_path(self) -> Path:
		return self.directory / "etat.sock"

	def configuration(self) -> Configuration:
		found = load(CONFIGURATION_TEST)
		return replace(
			found, path=self.directory / "antenne.toml", player=replace(found.player, state_socket=self.socket_path)
		)


def _silence(configuration: Configuration, points: Points) -> Silence:
	"""La surveillance d'une antenne qui s'entend toujours."""
	ear = Ear(InMemoryLevels(), Audio(output="pipewire", device="antenne", preview="casque"))
	return Silence(ear, configuration.dead_air, FixedClock(NOON), lambda *_line: None, points.notify)


def _settle(points: Points) -> None:
	"""Les notifications en cours sont reçues."""
	points.close()


@pytest.fixture
def threads() -> Iterator[ThreadPoolExecutor]:
	with ThreadPoolExecutor(2) as found:
		yield found


@pytest.fixture
def air(
	recorder: Recorder, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, threads: ThreadPoolExecutor
) -> Iterator[Air]:
	"""Son arrêt vient avant celui des fils, qui attendraient sans fin Machin cast."""
	monkeypatch.setattr(link, "RETRY", 0.05)
	monkeypatch.setattr(link, "PAUSE", 0.05)
	found = Air(recorder, Points(), tmp_path)
	found.configuration().path.write_bytes(CONFIGURATION_TEST.read_bytes())
	yield found
	found.stopping.set()
	if found.running is not None:
		found.running.result(WAITING)
	if found.player is not None:
		found.player.shut_down()


def _playing(title: str, event: str, public_text: str, start: datetime) -> contract.State:
	return contract.State(
		published_at=start,
		status=contract.STATUS_PLAYING,
		current=contract.PlayingSound(
			start=start,
			sound=contract.Sound(
				id=SOUNDS[title],
				type=contract.SOUND_TYPE_FILE,
				title=title,
				public_text=public_text,
				event=contract.Occurrence(id=EVENTS[event], name=event, priority=contract.PRIORITY_SHOW),
			),
		),
	)


# ─── Étant donné ───────────────────────────────────────────


@given("un plugin abonné à chaque point de Machin cast")
def subscribed(air: Air) -> None:
	names = core_points("cast.")
	assert names != []
	air.recorder.subscribe(air.points, "témoin", names)


@given("Machin cast est lancé")
def launched(air: Air, threads: ThreadPoolExecutor, caplog: pytest.LogCaptureFixture) -> None:
	caplog.set_level(logging.INFO)
	silence = _silence(air.configuration(), air.points)
	air.running = threads.submit(follow, air.configuration(), air.points, Live(), air.stopping, air.outdated, silence)


@given("une socket d'état qui n'envoie que des octets illisibles", target_fixture="connections")
def unreadable(air: Air, request: pytest.FixtureRequest) -> list[int]:
	connections: list[int] = []
	server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
	server.bind(str(air.socket_path))
	server.listen()
	request.addfinalizer(server.close)

	def serve() -> None:
		while True:
			try:
				client, _address = server.accept()
			except OSError:
				return
			with client:
				client.sendall(b"\x02\xff\xff")
			connections.append(1)

	threading.Thread(target=serve, daemon=True).start()
	return connections


# ─── Quand ─────────────────────────────────────────────────


@when(
	parsers.parse("Machin player joue « {title} » de l'événement « {event} », avec le texte public « {public_text} »")
)
def plays(air: Air, title: str, event: str, public_text: str) -> None:
	air.state = _playing(title, event, public_text, air.clock.now())
	air.follow()


@when(
	parsers.re(r"Machin player joue (?P<kind>un fichier de 200 s|un stream), de l'événement « Matinale » (?P<lent>.+)$")
)
def plays_kind(air: Air, kind: str, lent: str) -> None:
	air.state = _playing("Café à minuit", "Matinale", "Radio Thune", air.clock.now())
	sound = air.state.current.sound
	sound.artist = "Ada"
	if kind != "un stream":
		sound.duration_seconds = 200
	if lent != "en son nom":
		sound.lender.CopyFrom(contract.Reference(id=9, name="Nuit blanche"))
	air.follow()


@when("Machin player revient, toujours dans ce sonore")
def comes_back(air: Air) -> None:
	air.follow()


@when(parsers.re(r"(?P<seconds>\d+) secondes passent$"))
def pass_(air: Air, seconds: str) -> None:
	air.clock.advance(timedelta(seconds=int(seconds)))


@when(parsers.parse("{seconds:d} secondes passent, le sonore continue"))
def goes_on(air: Air, seconds: int) -> None:
	for _second in range(seconds):
		air.clock.advance(timedelta(seconds=1))
		air.state.current.position_seconds += 1
		air.follow()


@when(parsers.parse("{seconds:d} secondes passent, l'événement « {lender} » prête son nom"))
def lends(air: Air, seconds: int, lender: str) -> None:
	air.clock.advance(timedelta(seconds=seconds))
	air.state.current.sound.lender.CopyFrom(contract.Reference(id=9, name=lender))
	air.follow()


@when("Machin player relit la grille")
def rereads(air: Air) -> None:
	air.clock.advance(timedelta(seconds=1))
	air.state.grid_reread_at.FromDatetime(air.clock.now())
	air.follow()


@when(parsers.parse("Machin player, qui a déjà relu la grille, joue « {title} »"))
def plays_after_a_reread(air: Air, title: str) -> None:
	air.state = _playing(title, "Matinale", title, air.clock.now())
	air.state.grid_reread_at.FromDatetime(air.clock.now())
	air.follow()


@when("Machin player n'a rien à diffuser")
def dead_air(air: Air) -> None:
	air.state = contract.State(status=contract.STATUS_DEAD_AIR)
	air.follow()


@when("Machin player s'arrête")
def stops(air: Air) -> None:
	air.state = contract.State(status=contract.STATUS_STOPPED)
	air.follow()


@when("Machin player disparaît")
def disappears(air: Air) -> None:
	air.antenna.follow(None, air.clock.now())


@when(parsers.parse("{seconds:d} secondes passent, sans lui"))
def without_it(air: Air, seconds: int) -> None:
	for _second in range(seconds):
		air.clock.advance(timedelta(seconds=1))
		air.antenna.follow(None, air.clock.now())
	_settle(air.points)


@given(parsers.parse("Machin player ouvre l'antenne, et joue « {title} »"))
@when(parsers.parse("Machin player ouvre l'antenne, et joue « {title} »"))
def opens(air: Air, title: str) -> None:
	air.player = StateSocket(air.socket_path)
	air.player.open_()
	air.player.publish(_playing(title, "Matinale", title, datetime.now().astimezone()))


@when("Machin player ferme l'antenne")
def closes(air: Air) -> None:
	assert air.player is not None
	air.player.publish(contract.State(status=contract.STATUS_STOPPED))
	air.player.shut_down()


SETTINGS = {
	"change la durée d'un blanc": ("[outputs]", "[dead_air]\nduration = 7\n\n[outputs]"),
	"change la carte de l'antenne": ('output = "dummy"', 'output = "pipewire"\ndevice = "carte-2"'),
	"change les entrées audio": ("[outputs]", '[[audio.inputs]]\nname = "Studio"\ndevice = "studio"\n\n[outputs]'),
	"change la pré-écoute": ('preview = "preecoute-factice"', 'preview = "dummy"'),
	"change les lignes d'un tableau": ("[outputs]", "[interface]\ntable_rows = 500\n\n[outputs]"),
	"ne change rien": ("[outputs]", "# Une remarque.\n[outputs]"),
}


@when(parsers.re("la configuration (?P<fate>change .+|ne change rien)"))
def settings(air: Air, fate: str) -> None:
	path = air.configuration().path
	before, after = SETTINGS[fate]
	text = path.read_text(encoding="utf-8")
	assert text.count(before) == 1
	path.write_text(text.replace(before, after), encoding="utf-8")


@when("Machin cast est arrêté")
def halted(air: Air) -> None:
	assert air.running is not None
	air.stopping.set()
	air.code = air.running.result(WAITING)
	_settle(air.points)


@when("un second Machin cast est lancé sur la même antenne", target_fixture="second")
def second(air: Air) -> int:
	name = link.address(air.socket_path).replace("\0", "@")
	_wait(lambda: name in Path("/proc/net/unix").read_text(encoding="utf-8"))
	silence = _silence(air.configuration(), Points())
	return follow(air.configuration(), Points(), Live(), threading.Event(), threading.Event(), silence)


@when(parsers.parse("Machin cast s'y est connecté {times:d} fois"))
def connected(connections: list[int], times: int) -> None:
	_wait(lambda: len(connections) > times)


# ─── Alors ─────────────────────────────────────────────────


def _wait(condition: Any) -> None:
	limit = datetime.now() + timedelta(seconds=WAITING)
	while (not condition()) and (datetime.now() < limit):
		time.sleep(0.02)
	assert condition()


def _said(point: str, data: Mapping[str, Any]) -> str:
	if point == "cast.event_start":
		return str(data["event"].name)
	if point == "cast.sound_start":
		return str(data["sound"].public_text)
	return ""


@then("le plugin a reçu, dans l'ordre :")
def in_order(air: Air, datatable: list[list[str]]) -> None:
	assert [[point, _said(point, data)] for point, data in air.recorder.received] == datatable[1:]


@then(parsers.parse("depuis la coupure, le plugin a reçu, dans l'ordre : {points}"))
def since_the_cut(air: Air, points: str) -> None:
	assert [point for point, _data in air.recorder.received[3:]] == points.split(", ")


@then("le plugin a reçu « cast.start » avant tout, et « cast.stop » en dernier")
def from_start_to_stop(air: Air) -> None:
	names = [point for point, _data in air.recorder.received]
	assert (names[0], names[-1]) == ("cast.start", "cast.stop")
	assert (names.count("cast.start"), names.count("cast.stop")) == (1, 1)


@then("le plugin a reçu chaque point de Machin cast, sauf ceux du blanc, des ordres et du programme lui-même")
def every_point(air: Air) -> None:
	"""Les autres : silence.feature, cast_orders.feature, et « Lancé avant Machin player »."""
	others = {*core_points("cast.silence_"), "cast.order", "cast.start", "cast.stop"}
	assert {point for point, _data in air.recorder.received} == {*core_points("cast.")} - others


@then("rien de ce qu'il a reçu ne peut être changé")
def all_frozen(air: Air) -> None:
	assert mutable(tuple(air.recorder.received), "reçu") == []


@then(parsers.re(r"le plugin a reçu l'événement « Matinale », (?P<lent>.+)$"))
def event_received(air: Air, lent: str) -> None:
	lenders = {"sans prêt": None, "prêté par « Nuit blanche »": Event(9, "Nuit blanche")}
	data = air.recorder.of("cast.event_start")[0]
	assert (data["event"], data["lender"]) == (Event(3, "Matinale"), lenders[lent])


@then(
	parsers.parse(
		"le plugin a reçu le sonore « {title} », de « {artist} », publié « {public_text} », et sa durée est {duration}"
	)
)
def sound_received(air: Air, title: str, artist: str, public_text: str, duration: str) -> None:
	durations = {"0:03:20": timedelta(seconds=200), "inconnue": None}
	sound = Sound(SOUNDS[title], public_text, artist, title, NOON, durations[duration])
	assert air.recorder.of("cast.sound_start") == [{"instant": NOON, "sound": sound}]


@then(parsers.parse("le plugin a reçu « {point} » {times:d} fois"))
def received(air: Air, point: str, times: int) -> None:
	assert len(air.recorder.of(point)) == times


@then("le plugin a reçu « cast.air_back » 1 fois, avant le deuxième « cast.sound_start »")
def back(air: Air) -> None:
	told = [point for point, _data in air.recorder.received if point in ("cast.air_back", "cast.sound_start")]
	assert told == ["cast.sound_start", "cast.air_back", "cast.sound_start"]


@given(parsers.re(r"le plugin reçoit « (?P<point>[^»]+) »$"))
@then(parsers.re(r"le plugin reçoit « (?P<point>[^»]+) »$"))
def receives(air: Air, point: str) -> None:
	_wait(lambda: len(air.recorder.of(point)) >= 1)


@then(parsers.parse("le plugin reçoit « {point} » une deuxième fois"))
def receives_again(air: Air, point: str) -> None:
	_wait(lambda: len(air.recorder.of(point)) == 2)


@then("Machin cast rend le code 0, et demande à se relancer")
def starts_again(air: Air) -> None:
	assert air.running is not None
	assert (air.running.result(WAITING), air.outdated.is_set()) == (0, True)


@then("Machin cast rend le code 0")
def stopped_well(air: Air) -> None:
	assert air.code == 0


@then("le second rend le code 1")
def refused(second: int) -> None:
	assert second == 1


@then("le journal dit 1 fois que l'état de Machin player ne se lit pas")
def told_once(caplog: pytest.LogCaptureFixture) -> None:
	told = [record for record in caplog.records if "l'état de Machin player ne se lit pas" in record.getMessage()]
	assert len(told) == 1
