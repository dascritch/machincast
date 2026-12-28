"""Scénarios du blanc que Machin cast entend à l'antenne (https://github.com/dascritch/machincast/issues/1133).

La surveillance se joue sans son ni attente : les niveaux viennent de la doublure du port, et chaque pas de l'horloge est
une relève.
"""

import logging
import threading
from collections.abc import Sequence
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

import psycopg
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from machincast import runs
from machincast.cast.silence import SILENCE, Ear, Silence
from machincast.clock import FixedClock
from machincast.configuration import Audio, Database, DeadAirSettings
from machincast.database import Role
from machincast.listening.level_reading import Reading
from machincast.plugins.points import Points
from machincast.shared.protocol import player_pb2 as contract
from tests.database_fixtures import configuration_test
from tests.doubles.levels import InMemoryLevels
from tests.plugin_steps import Recorder, mutable

scenarios("silence.feature")

NOON = datetime(2026, 12, 27, 12, tzinfo=UTC)
PLAYING = contract.State(status=contract.STATUS_PLAYING, current=contract.PlayingSound(sound=contract.Sound(id=12)))
STATES = {
	"est arrêté": contract.State(status=contract.STATUS_STOPPED, current=PLAYING.current),
	"n'a rien à diffuser": contract.State(status=contract.STATUS_DEAD_AIR),
	"fait un blanc prévu entre deux sonores": contract.State(status=contract.STATUS_PLAYING),
	"est injoignable": None,
}
HEARD = -20.0
SILENT = float("-inf")


class Watch:
	"""La surveillance, ce qu'elle entend et ce qu'elle écrit."""

	def __init__(self, recorder: Recorder) -> None:
		self.clock = FixedClock(NOON)
		self.levels = InMemoryLevels()
		self.points = Points()
		self.recorder = recorder
		recorder.subscribe(self.points, "témoin", ["cast.silence_start", "cast.silence_stop"])
		self.lines: list[tuple[str, str, str]] = []
		self.ear = Ear(self.levels, Audio(output="pipewire", device="antenne", preview="casque"))
		settings = DeadAirSettings(duration=timedelta(seconds=10), threshold=-60)
		self.silence = Silence(self.ear, settings, self.clock, self._write, self.points.notify)

	def _write(self, level: str, kind: str, message: str, _instant: datetime) -> None:
		self.lines.append((level, kind, message))

	def goes_on(self, seconds: int) -> None:
		for _second in range(seconds):
			self.clock.advance(timedelta(seconds=1))
			self.silence.step()

	def hears(self, peaks: Sequence[float], seconds: int) -> None:
		"""Les écoutes ouvertes, et celles qui s'ouvriront, donnent ces crêtes à chaque relève."""
		self.levels.arriving = [Reading([peak], [peak]) for peak in peaks]
		for listening in self.levels.opened:
			listening.arriving = self.levels.arriving
		self.goes_on(seconds)

	def incidents(self) -> int:
		return len([line for line in self.lines if line[0] == "incident"])


# ─── Étant donné ───────────────────────────────────────────


@given("Machin cast guette un blanc de 10 secondes sous -60 dB", target_fixture="watch")
def watching(recorder: Recorder) -> Watch:
	return Watch(recorder)


@given("un sonore est à l'antenne, et s'entend")
def playing(watch: Watch) -> None:
	watch.silence.follow(PLAYING)
	watch.hears([HEARD], 5)


@given("un serveur audio qui ne libère plus la carte")
def retained(watch: Watch) -> None:
	for listening in watch.levels.opened:
		listening.releasing = False


@given("une antenne sur une sortie ALSA")
def without_port(watch: Watch) -> None:
	watch.ear.audio = replace(watch.ear.audio, output="alsa")


# ─── Quand ─────────────────────────────────────────────────


@when(parsers.re(r"l'antenne se tait (?P<seconds>\d+) secondes?"))
def silent(watch: Watch, seconds: str) -> None:
	watch.hears([SILENT], int(seconds))


@when(parsers.re(r"l'antenne s'entend (?P<seconds>\d+) secondes?"))
def heard(watch: Watch, seconds: str) -> None:
	watch.hears([HEARD], int(seconds))


@when(parsers.parse("l'antenne est à {level:d} dB pendant {seconds:d} secondes"))
def at_level(watch: Watch, level: int, seconds: int) -> None:
	watch.hears([level, SILENT], seconds)


@when(parsers.parse("l'écoute de l'antenne ne donne plus rien pendant {seconds:d} secondes"))
def frozen(watch: Watch, seconds: int) -> None:
	watch.hears([], seconds)


@when(parsers.parse("l'écoute de l'antenne est refusée : « {reason} »"))
def refused(watch: Watch, reason: str) -> None:
	watch.levels.refusal = reason
	watch.levels.opened[-1].problem = reason


@when(parsers.parse("{seconds:d} secondes passent"))
def pass_(watch: Watch, seconds: int) -> None:
	watch.goes_on(seconds)


@when("un sonore est à l'antenne")
def plays_again(watch: Watch) -> None:
	watch.silence.follow(PLAYING)


@when(parsers.re(f"Machin player (?P<state>{'|'.join(STATES)})"))
def player_state(watch: Watch, state: str) -> None:
	watch.silence.follow(STATES[state])


@when("la surveillance est lancée", target_fixture="thread")
def launched(watch: Watch, caplog: pytest.LogCaptureFixture) -> threading.Thread:
	caplog.set_level(logging.INFO)
	thread = threading.Thread(target=watch.silence.run, args=(threading.Event(),), daemon=True)
	thread.start()
	return thread


def _note(database: Database) -> None:
	runs.note(database, Role.CAST, "incident", SILENCE, "nothing above -60 dB heard for 12 s", NOON)


@when("Machin cast y note un blanc")
def written(empty_database: psycopg.Connection[tuple[object, ...]]) -> None:
	database = configuration_test().database
	_note(replace(database, production=database.test))


@when("Machin cast note un blanc dans une base injoignable")
def unwritten(tmp_path: Path) -> None:
	_note(replace(configuration_test().database, socket=tmp_path))


# ─── Alors ─────────────────────────────────────────────────


@then("le log ne dit rien")
def nothing_said(watch: Watch) -> None:
	assert watch.lines == []


@then("le log dit :")
def lines(watch: Watch, datatable: list[list[str]]) -> None:
	assert [list(line) for line in watch.lines] == datatable[1:]


@then(parsers.re(r"le log compte (?P<count>\d+) incidents?$"))
def incidents(watch: Watch, count: str) -> None:
	assert watch.incidents() == int(count)


@then("le log compte 1 incident, et le retour du son")
def back(watch: Watch) -> None:
	assert [line[0] for line in watch.lines] == ["incident", "info"]


@then(
	parsers.parse(
		"les plugins ont reçu « cast.silence_start », puis « cast.silence_stop » après {seconds:d} secondes de blanc"
	)
)
def told(watch: Watch, seconds: int) -> None:
	watch.points.close()
	start = {"instant": NOON + timedelta(seconds=17), "since": NOON + timedelta(seconds=5), "reason": ""}
	stop = {"instant": NOON + timedelta(seconds=5 + seconds), "seconds": seconds}
	assert watch.recorder.received == [("cast.silence_start", start), ("cast.silence_stop", stop)]
	assert mutable(tuple(watch.recorder.received), "reçu") == []


@then("l'écoute de l'antenne est fermée")
def closed(watch: Watch) -> None:
	assert [listening.closed for listening in watch.levels.opened] == [True]


@then(parsers.parse("l'écoute de l'antenne s'est ouverte {times:d} fois, une seule à la fois"))
def one_at_a_time(watch: Watch, times: int) -> None:
	states = [listening.closed for listening in watch.levels.opened]
	assert len(states) == times
	assert all(states[:-1])


@then("elle s'arrête d'elle-même")
def ends(thread: threading.Thread) -> None:
	thread.join(5)
	assert not thread.is_alive()


@then(parsers.parse("le journal parle de « {text} »"))
def journal_mentions(caplog: pytest.LogCaptureFixture, text: str) -> None:
	assert text in caplog.text


@then(parsers.parse("la base garde l'incident « {kind} »"))
def kept(empty_database: psycopg.Connection[tuple[object, ...]], kind: str) -> None:
	found = empty_database.execute("SELECT level, kind, message FROM log ORDER BY id DESC LIMIT 1").fetchone()
	assert found == ("incident", kind, "nothing above -60 dB heard for 12 s")
