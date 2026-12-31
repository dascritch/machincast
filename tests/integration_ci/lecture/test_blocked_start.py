"""Le démarrage bloqué, à l'antenne comme en pré-écoute (https://github.com/dascritch/machincast/issues/1212).

La CI joue ces scénarios à chaque PR, avec GStreamer et la sortie factice, sans carte son, Qt ni base. Le temps des délais
de garde est donné par le scénario ; seul le son joue en temps réel.
"""

import logging
import time
from collections.abc import Callable
from pathlib import Path
from typing import Protocol

import gi
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

gi.require_version("Gst", "1.0")
from gi.repository import Gst  # noqa: E402

from machincast.configuration import Audio  # noqa: E402
from machincast.interface.playback_gstreamer import GStreamerPlayback, GStreamerPlaybacks  # noqa: E402
from machincast.interface.playback_port import Destination, Playback  # noqa: E402
from machincast.interface.preview_player import Player, Source  # noqa: E402
from machincast.player.engine import Track, TrackOptions  # noqa: E402

scenarios("blocked_start.feature")

SOUND_FILES = Path(__file__).resolve().parents[2] / "fichiers-sonores"
DUMMY = Audio(output="dummy", device=None, preview="casque")
DELAY = 10.0
"""Secondes réelles laissées à un fichier d'une seconde pour démarrer, puis pour finir."""


class Hold:
	"""Retient le premier démarrage d'un lecteur : la sortie garde la première donnée reçue, donc attend, jusqu'à ce que le
	lecteur reparte de zéro. Comme quand playbin3 ne branche pas de décodeur, il n'atteint jamais l'état PLAYING."""

	def __init__(self) -> None:
		self.held = False

	def on(self, player: Gst.Element) -> None:
		entry = player.get_property("audio-sink").get_static_pad("sink")
		entry.add_probe(Gst.PadProbeType.BLOCK_DOWNSTREAM, self._pass)

	def _pass(self, _pad: Gst.Pad, _info: Gst.PadProbeInfo) -> Gst.PadProbeReturn:
		if self.held:
			return Gst.PadProbeReturn.PASS
		self.held = True
		return Gst.PadProbeReturn.OK


class Bench(Protocol):
	"""Un lecteur dont le scénario tient l'horloge."""

	now: float
	hold: Hold

	def start(self, path: Path) -> None: ...

	def follow(self) -> None:
		"""Une relève, comme en fait la diffusion ou le minuteur de la fenêtre."""
		...

	def finished(self) -> bool:
		"""Le sonore a joué jusqu'à sa fin, sans erreur."""
		...

	def close(self) -> None: ...


class OnAir:
	"""Une voie de l'antenne."""

	def __init__(self) -> None:
		self.now, self.hold = 0.0, Hold()
		self.track: Track | None = None

	def start(self, path: Path) -> None:
		self.track = Track(path, DUMMY, None, TrackOptions(), clock=lambda: self.now)
		self.hold.on(self.track._player)
		self.track.start()

	def follow(self) -> None:
		assert self.track is not None
		self.track.handle()

	def finished(self) -> bool:
		assert self.track is not None
		return self.track.state == "finished"

	def close(self) -> None:
		assert self.track is not None
		self.track.cut()


class HeldPlaybacks(GStreamerPlaybacks):
	"""L'adaptateur de la pré-écoute, dont chaque lecture passe par la retenue : seule la première est bloquée."""

	def __init__(self, hold: Hold) -> None:
		self.hold = hold

	def file(self, path: Path, destination: Destination) -> Playback:
		playback = super().file(path, destination)
		assert isinstance(playback, GStreamerPlayback)
		self.hold.on(playback.pipeline)
		return playback


class PreListen:
	"""Le lecteur de la fenêtre de pré-écoute."""

	def __init__(self) -> None:
		self.now, self.hold = 0.0, Hold()
		self.player = Player("dummy", "casque", port=HeldPlaybacks(self.hold))
		self.player.clock = lambda: self.now

	def start(self, path: Path) -> None:
		self.player.load(Source(path.name, str(path), stream=False, duration=1.0))
		self.player.read()

	def follow(self) -> None:
		self.player.read_off()

	def finished(self) -> bool:
		assert self.player.error is None, self.player.error
		return not self.player.active()

	def close(self) -> None:
		self.player.halt()


BENCHES: dict[str, type[OnAir] | type[PreListen]] = {"l'antenne": OnAir, "la pré-écoute": PreListen}


@given(parsers.re(r"(?P<name>l'antenne|la pré-écoute), dont le premier démarrage se bloque"), target_fixture="bench")
def held_bench(name: str, request: pytest.FixtureRequest) -> Bench:
	bench = BENCHES[name]()
	request.addfinalizer(bench.close)
	return bench


def _wait(condition: Callable[[], bool], otherwise: str) -> None:
	limit = time.monotonic() + DELAY
	while not condition():
		assert time.monotonic() < limit, otherwise
		time.sleep(0.01)


@when(parsers.parse("le sonore « {name} » y démarre"))
def starts(bench: Bench, name: str) -> None:
	bench.start(SOUND_FILES / name)
	_wait(lambda: bench.hold.held, "le premier démarrage n'a pas été retenu")


@when(parsers.re(r"(?P<seconds>[\d,]+) seconde passe"))
def passes(bench: Bench, seconds: str) -> None:
	bench.now += float(seconds.replace(",", "."))
	bench.follow()


@then("le sonore joue jusqu'à sa fin")
def plays_to_its_end(bench: Bench) -> None:
	def finished() -> bool:
		bench.follow()
		return bench.finished()

	_wait(finished, "le sonore ne s'entend toujours pas")


@then(parsers.re(r"(?P<count>aucune|une) relance (?:n'est|est) notée au journal"))
def relaunches(caplog: pytest.LogCaptureFixture, count: str) -> None:
	noted = [record.getMessage() for record in caplog.records if record.levelno == logging.WARNING]
	assert len(noted) == {"aucune": 0, "une": 1}[count], noted
