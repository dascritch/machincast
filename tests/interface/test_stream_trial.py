"""Scénarios des règles du test d'un flux, sans GStreamer ni réseau (https://github.com/dascritch/machincast/issues/1015).

Aucune étape n'attend : le scénario relève l'écoute, ou fait passer le délai, à la place des minuteurs.
"""

from collections.abc import Iterator
from datetime import timedelta

import pytest
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.interface.stream_port import Heard
from machincast.interface.stream_trial import StreamTrial
from tests.doubles.streams import InMemoryStreams

scenarios("stream_trial.feature")


class Bench:
	"""Le test, ses flux en mémoire et ses verdicts."""

	def __init__(self) -> None:
		self.port = InMemoryStreams(Heard())
		self.trial = StreamTrial(stream_port=self.port)
		self.verdicts: list[tuple[bool, str]] = []
		self.trial.finished.connect(lambda answers, detail: self.verdicts.append((answers, detail)))


@pytest.fixture
def bench(qtbot: QtBot) -> Iterator[Bench]:
	found = Bench()
	yield found
	found.trial.halt()


@given("un test de flux, sur un flux en mémoire")
def trial_in_memory(bench: Bench) -> None:
	assert not bench.trial.ongoing()


@when(parsers.parse("le test est lancé sur « {address} »"))
def launch(bench: Bench, address: str) -> None:
	bench.trial.launch(address)


@when(
	parsers.re(
		r"le flux a donné (?P<seconds>[\d,]+) secondes? de son, de type (?:« (?P<type_>[^»]+) »|inconnu),"
		r" à (?:(?P<bitrate>\d+) bit/s|débit inconnu)"
	)
)
def heard(bench: Bench, seconds: str, type_: str | None, bitrate: str | None) -> None:
	known = None
	if bitrate is not None:
		known = int(bitrate)
	bench.port.opened[-1].heard = Heard(timedelta(seconds=float(seconds.replace(",", "."))), type_, known)
	bench.trial.read_off()


@when(parsers.parse("le flux s'arrête sur l'erreur « {problem} »"))
def fails(bench: Bench, problem: str) -> None:
	bench.port.opened[-1].problem = problem
	bench.trial.read_off()


@when("le délai du test est passé")
def expires(bench: Bench) -> None:
	bench.trial.expire()


@when("le test est arrêté")
def halts(bench: Bench) -> None:
	bench.trial.halt()


@then("le test est en cours")
def ongoing(bench: Bench) -> None:
	assert bench.trial.ongoing()
	assert bench.verdicts == []


@then(parsers.parse("le flux répond : « {detail} »"))
def answers(bench: Bench, detail: str) -> None:
	assert bench.verdicts == [(True, detail)]


@then(parsers.parse("le flux ne répond pas : « {detail} »"))
def does_not_answer(bench: Bench, detail: str) -> None:
	assert bench.verdicts == [(False, detail)]


@then("le test est fini, sa connexion fermée")
def closed(bench: Bench) -> None:
	assert not bench.trial.ongoing()
	assert bench.port.opened[-1].closed


@then("aucun flux n'a été écouté")
def nothing_opened(bench: Bench) -> None:
	assert bench.port.opened == []


@then("le test n'a rendu aucun verdict")
def no_verdict(bench: Bench) -> None:
	assert bench.verdicts == []
