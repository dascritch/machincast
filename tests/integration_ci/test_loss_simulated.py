"""Le sonore à l'antenne qui ne donne plus de son, en temps virtuel (https://github.com/dascritch/machincast/issues/774).

Ces tests fixent la transition et l'ordre des événements d'un même pas, que décrit
doc/fr/developpement/adr-774-sonore-sans-son.md. Ils tournent en CI sans GStreamer, Qt, PostgreSQL ni attente réelle.
"""

from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pytest

from machincast.clock import FixedClock
from machincast.configuration import DeadAirSettings
from machincast.player.audio import InMemoryAudioStub, SimulatedTrack
from machincast.player.broadcast import Broadcast
from machincast.player.broadcast_types import Parameters
from machincast.player.engine import PlaybackTrack, TrackOptions
from machincast.player.loss_rules import GUARD_DELAY, DeadAir
from machincast.player.rundown import Item
from machincast.player.state import INTRANET, Request
from machincast.randomness import create_randomness
from machincast.shared.grid import Event, Priority
from tests.doubles.airplay import InMemoryRepository as InMemoryAirplay
from tests.doubles.publisher import InMemoryPublisherStub
from tests.doubles.schedule import InMemoryRepository as InMemorySchedule
from tests.doubles.sound import InMemoryRepository as InMemorySounds

START = datetime(2026, 10, 14, 20, 0, 0, tzinfo=ZoneInfo("Europe/Paris"))
MINUTE = timedelta(minutes=1)
FIRST, SECOND, STREAM, SHOW = 1, 2, 3, 4
"""Les sonores : deux fichiers du fil musical, le stream d'une émission, et le fichier d'une autre."""
ADDRESS = "https://radio.example/direct"
DEAD_AIR = DeadAir(timedelta(seconds=2), timedelta(seconds=8), None)
"""Un blanc constaté 10 secondes après le début du sonore, quand le délai de garde expire aussi."""


@dataclass(frozen=True)
class Fault:
	"""Ce que la voie d'un sonore a de défaillant."""

	blocked: bool = False
	frozen: bool = False
	dead_air: DeadAir | None = None


class FaultyTrack(SimulatedTrack):
	"""Une voie sans son : bloquée ou gelée passé le délai de garde, en blanc une fois sa durée écoulée."""

	def __init__(self, clock: FixedClock, duration: timedelta | None, fault: Fault) -> None:
		super().__init__(clock, duration)
		self.fault = fault
		self.volume = 1.0

	def _expired(self) -> bool:
		return (self.state == "playing") and (self.clock.now() - self.start >= GUARD_DELAY)

	def blocked(self) -> bool:
		return (self.fault.blocked) and (self._expired())

	def frozen(self) -> bool:
		return (self.fault.frozen) and (self._expired())

	def dead_air(self) -> DeadAir | None:
		found = self.fault.dead_air
		if (found is None) or (self.clock.now() - self.start < found.position + found.duration):
			return None
		self.fault = replace(self.fault, dead_air=None)
		return found

	def heard(self) -> bool:
		return False

	def fade(self, target: float, duration: timedelta) -> None:
		self.volume = target


class FaultyEngine(InMemoryAudioStub):
	"""Le moteur simulé, dont la première voie de certains sonores est défaillante."""

	def __init__(self, clock: FixedClock, faults: dict[str, Fault]) -> None:
		super().__init__(clock)
		self.faults = dict(faults)
		self.faulty: list[FaultyTrack] = []

	def play(self, path: Path | str, duration: timedelta | None, options: TrackOptions | None = None) -> PlaybackTrack:
		fault = self.faults.pop(str(path), None)
		if fault is None:
			return super().play(path, duration, options)
		track = FaultyTrack(self.clock, duration, fault)
		self.faulty.append(track)
		self._tracks.append(track)
		return track


@dataclass
class Requests:
	"""La socket d'état : les demandes à traiter au prochain pas, et leur réponse."""

	waiting: list[Request] = field(default_factory=list)
	published: list[dict[str, Any]] = field(default_factory=list)

	def open_(self) -> None:
		pass

	def requests(self) -> list[Request]:
		asked, self.waiting = self.waiting, []
		return asked

	def publish(self, state: dict[str, Any]) -> None:
		self.published.append(state)


@dataclass
class Air:
	"""Une diffusion simulée, son horloge et ce qu'elle a noté."""

	broadcast: Broadcast
	clock: FixedClock
	engine: FaultyEngine
	airplay: InMemoryAirplay
	requests: Requests

	def advance(self, seconds: int) -> None:
		"""Un pas par seconde."""
		for _ in range(seconds):
			self.clock.advance(timedelta(seconds=1))
			self.broadcast.step()

	@property
	def on_air(self) -> int | None:
		if self.broadcast.current is None:
			return None
		return self.broadcast.current.play.sound

	def incidents(self) -> list[tuple[str, datetime, int | None]]:
		return [
			(record.kind, record.instant, record.sound) for record in self.airplay._logs if record.level == "incident"
		]

	def played(self) -> list[int]:
		return [record.play.sound for record in self.airplay._plays]


def event(identifier: int, priority: Priority, start: datetime | None = None) -> Event:
	end = None
	if start is not None:
		end = start + 30 * MINUTE
	return Event(identifier, f"Événement {identifier}", priority, start, end, frozenset(), START)


def on_air(faults: dict[str, Fault], *events: tuple[Event, int], fallback: bool = False) -> Air:
	"""La diffusion du fil musical, FIRST puis SECOND, et de ces événements, chacun avec son sonore, au premier pas."""
	clock = FixedClock(START)
	schedule, sounds, airplay, requests = InMemorySchedule(), InMemorySounds(), InMemoryAirplay(), Requests()
	silent = timedelta(0)
	for sound in (FIRST, SECOND, SHOW):
		sounds.add_sound(sound, location=f"/f{sound}.flac")
		sounds.set_play_parameters(
			sound, Parameters(MINUTE, silent, silent, location=f"/f{sound}.flac"), path=f"/f{sound}.flac"
		)
	sounds.add_sound(STREAM, location=ADDRESS)
	sounds.set_play_parameters(
		STREAM, Parameters(None, silent, silent, stream=True, address=ADDRESS, location=ADDRESS), path=ADDRESS
	)
	schedule.add_event(
		event(1, Priority.BACKGROUND_PROGRAMMING),
		items=[Item(id=1, position=1, sound=FIRST, bank=None), Item(id=2, position=2, sound=SECOND, bank=None)],
	)
	for one, sound in events:
		schedule.add_event(one, items=[Item(id=10 * one.id, position=1, sound=sound, bank=None)])
	engine = FaultyEngine(clock, faults)
	broadcast = Broadcast(
		engine=engine,
		clock=clock,
		randomness=create_randomness(0),
		schedule_repository=schedule,
		sound_repository=sounds,
		airplay_repository=airplay,
		publisher=InMemoryPublisherStub(),
		state=requests,  # type: ignore[arg-type]
		dead_air=DeadAirSettings(fallback=fallback),
	)
	broadcast.start()
	broadcast.step()
	return Air(broadcast, clock, engine, airplay, requests)


def streamed(fault: Fault, *, fallback: bool = False) -> Air:
	"""Une émission dont le stream a cette défaillance, au-dessus du fil musical."""
	return on_air({ADDRESS: fault}, (event(2, Priority.SHOW, START), STREAM), fallback=fallback)


LOST = START + GUARD_DELAY


# ─── La transition ─────────────────────────────────────────


@pytest.mark.parametrize(
	("fault", "fallback", "incident"),
	[
		pytest.param(Fault(blocked=True), False, "blocked playback", id="lecteur bloqué"),
		pytest.param(Fault(dead_air=DEAD_AIR), True, "dead air in a sound", id="blanc, avec secours"),
	],
)
def test_a_lost_file_leaves_the_air_to_the_next_sound(fault: Fault, fallback: bool, incident: str) -> None:
	air = on_air({"/f1.flac": fault}, fallback=fallback)
	air.advance(9)
	assert (air.on_air, air.incidents()) == (FIRST, [])
	air.advance(1)
	assert (air.on_air, air.incidents()) == (SECOND, [(incident, LOST, FIRST)])
	assert air.airplay._plays[0].end == LOST
	assert air.engine.faulty[0].state == "cut"
	assert air.broadcast.probe is None


def test_a_frozen_stream_leaves_the_air_and_will_be_reconnected() -> None:
	air = streamed(Fault(frozen=True))
	air.advance(10)
	assert (air.on_air, air.incidents()) == (FIRST, [("dropped stream", LOST, STREAM)])
	assert air.engine.faulty[0].state == "cut"
	probe = air.broadcast.probe
	assert probe is not None
	assert (probe.track, probe.dead_air, probe.next_attempt) == (None, False, LOST + timedelta(seconds=5))


def test_a_silent_stream_leaves_the_air_but_its_track_keeps_listening() -> None:
	air = streamed(Fault(dead_air=DEAD_AIR), fallback=True)
	air.advance(10)
	assert (air.on_air, air.incidents()) == (FIRST, [("dead air in a sound", LOST, STREAM)])
	(track,) = air.engine.faulty
	assert (track.state, track.volume) == ("playing", 0.0)
	probe = air.broadcast.probe
	assert probe is not None
	assert (probe.track, probe.dead_air) == (track, True)


@pytest.mark.parametrize("name", ["fichier", "stream"])
def test_without_fallback_a_dead_air_is_only_noted(name: str) -> None:
	fault = Fault(dead_air=DEAD_AIR)
	air, sound = on_air({"/f1.flac": fault}), FIRST
	if name == "stream":
		air, sound = streamed(fault), STREAM
	air.advance(12)
	assert (air.on_air, air.incidents()) == (sound, [("dead air in a sound", LOST, sound)])
	assert air.airplay._plays[0].end is None
	assert air.broadcast.probe is None


# ─── L'ordre des événements d'un même pas ──────────────────


def test_a_blocked_player_is_seen_before_its_dead_air() -> None:
	air = on_air({"/f1.flac": Fault(blocked=True, dead_air=DEAD_AIR)}, fallback=True)
	air.advance(10)
	assert air.incidents() == [("blocked playback", LOST, FIRST)]


def test_a_frozen_stream_is_seen_before_its_dead_air() -> None:
	"""Gelée, sa voie ne servirait pas de sonde : la connexion se refait."""
	air = streamed(Fault(frozen=True, dead_air=DEAD_AIR), fallback=True)
	air.advance(10)
	assert air.incidents() == [("dropped stream", LOST, STREAM)]
	assert air.engine.faulty[0].state == "cut"


def test_a_sound_that_ends_in_the_same_step_is_not_lost() -> None:
	last = DeadAir(timedelta(seconds=52), timedelta(seconds=8), None)
	air = on_air({"/f1.flac": Fault(dead_air=last)}, fallback=True)
	air.advance(60)
	assert (air.on_air, air.incidents()) == (SECOND, [])


def test_a_loss_comes_before_the_event_that_starts_in_the_same_step() -> None:
	"""Le passage finit en incident, pas en coupure nette, et l'événement prend l'antenne au même pas."""
	air = on_air({"/f1.flac": Fault(blocked=True)}, (event(2, Priority.SHOW, LOST), SHOW))
	air.advance(10)
	assert (air.played(), air.on_air) == ([FIRST, SHOW], SHOW)
	assert air.incidents() == [("blocked playback", LOST, FIRST)]
	assert air.airplay._plays[0].cut is False


def test_a_loss_comes_before_a_request_of_the_same_step() -> None:
	"""La demande visait un sonore qui vient de laisser l'antenne : elle ne prend pas le suivant pour lui."""
	air = on_air({"/f1.flac": Fault(blocked=True)})
	air.advance(9)
	answers: list[Any] = []
	air.requests.waiting = [Request(item="sound", origin=INTRANET, reply="1", answer=answers.append)]
	air.advance(1)
	assert (air.played(), air.on_air) == ([FIRST, SECOND], SECOND)
	assert air.incidents() == [("blocked playback", LOST, FIRST)]
	(answer,) = answers
	assert "nothing on air" in str(answer)


# ─── L'échéance ────────────────────────────────────────────


def test_a_deadline_passed_while_the_loop_was_late_is_seen_at_its_next_step() -> None:
	"""L'incident a l'heure du pas qui le voit, une seule fois : une échéance ne se rattrape pas à son heure."""
	air = on_air({"/f1.flac": Fault(blocked=True)})
	late = START + timedelta(seconds=25)
	air.clock.advance(timedelta(seconds=25))
	air.broadcast.step()
	air.broadcast.step()
	assert air.incidents() == [("blocked playback", late, FIRST)]
	assert (air.on_air, air.airplay._plays[0].end) == (SECOND, late)
