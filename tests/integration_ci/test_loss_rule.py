"""Le sonore à l'antenne qui ne donne plus de son : la règle, en Python pur
(https://github.com/dascritch/machincast/issues/774).

Ce test ne charge ni GStreamer, ni Qt, et ne joint pas la base : la voie est un faux, qui note ce qu'on lui demande.
"""

from datetime import timedelta
from types import SimpleNamespace
from typing import cast

import pytest

from machincast.player import loss_rules
from machincast.player.broadcast_types import Parameters, Playback
from machincast.player.loss_rules import Blocked, DeadAir, Frozen, Leaves, Loss, Stays, observed, transition

SILENT = DeadAir(timedelta(seconds=20), timedelta(seconds=10), -95.0)


class Track:
	"""Une voie où tout arrive au même pas, sauf ce qui est nommé."""

	def __init__(self, *absent: str) -> None:
		self.absent = absent
		self.asked: list[str] = []

	def _answer(self, name: str) -> bool:
		self.asked.append(name)
		return name not in self.absent

	def blocked(self) -> bool:
		return self._answer("blocked")

	def frozen(self) -> bool:
		return self._answer("frozen")

	def dead_air(self) -> DeadAir | None:
		if self._answer("dead_air"):
			return SILENT
		return None


@pytest.mark.parametrize(
	("stream", "absent", "loss", "asked"),
	[
		pytest.param(False, (), Blocked(), ["blocked"], id="fichier : bloqué d'abord"),
		pytest.param(False, ("blocked",), SILENT, ["blocked", "dead_air"], id="fichier : puis en blanc"),
		pytest.param(True, (), Frozen(), ["frozen"], id="stream : gelé d'abord"),
		pytest.param(True, ("frozen",), SILENT, ["frozen", "dead_air"], id="stream : puis en blanc"),
		pytest.param(False, ("blocked", "dead_air"), None, ["blocked", "dead_air"], id="rien"),
	],
)
def test_a_step_gives_at_most_one_event_in_this_order(
	stream: bool, absent: tuple[str, ...], loss: Loss | None, asked: list[str]
) -> None:
	track = Track(*absent)
	playback = SimpleNamespace(track=track, parameters=SimpleNamespace(stream=stream))
	assert observed(cast(Playback, playback)) == loss
	assert track.asked == asked


NONE = timedelta(0)
FILE = Parameters(timedelta(minutes=1), NONE, NONE, location="/f1.flac")
STREAM = Parameters(None, NONE, NONE, stream=True, address="https://radio.example/direct")


@pytest.mark.parametrize(
	("loss", "sound", "fallback", "expected"),
	[
		pytest.param(
			Blocked(),
			FILE,
			False,
			Leaves("blocked playback", "/f1.flac: no sound 10 seconds after its start, the next sound is played"),
			id="lecteur bloqué",
		),
		pytest.param(
			Frozen(),
			STREAM,
			False,
			Leaves(
				"dropped stream",
				"https://radio.example/direct: no sound for 10 seconds, without a player error: the connection stays"
				" open, but nothing arrives any more",
			),
			id="stream gelé",
		),
		pytest.param(
			SILENT,
			FILE,
			False,
			Stays(
				"dead air in a sound",
				"/f1.flac: dead air of 10 s at 0:20.0 of the sound, average level -95.0 dB",
			),
			id="blanc, noté seulement",
		),
		pytest.param(
			SILENT,
			FILE,
			True,
			Leaves(
				"dead air in a sound",
				"/f1.flac: dead air of 10 s at 0:20.0 of the sound, average level -95.0 dB, the next sound is played",
			),
			id="blanc d'un fichier, avec secours",
		),
		pytest.param(
			SILENT,
			STREAM,
			True,
			Leaves(
				"dead air in a sound",
				"https://radio.example/direct: dead air of 10 s at 0:20.0 of its playback, average level -95.0 dB, the"
				" stream leaves the on-air output until its sound comes back",
				listening=True,
			),
			id="blanc d'un stream, avec secours",
		),
	],
)
def test_what_a_loss_makes_of_the_sound(
	loss: Loss, sound: Parameters, fallback: bool, expected: Leaves | Stays
) -> None:
	assert transition(loss, sound, fallback=fallback) == expected


def test_a_digital_silence_has_no_level() -> None:
	said = transition(DeadAir(timedelta(0), timedelta(seconds=1.5), None), FILE, fallback=False)
	assert said == Stays("dead air in a sound", "/f1.flac: dead air of 1.5 s at 0:00.0 of the sound, digital silence")


def test_the_guard_delay_is_the_one_of_the_engine() -> None:
	engine = pytest.importorskip("machincast.player.engine")
	assert engine.GUARD_DELAY is loss_rules.GUARD_DELAY
