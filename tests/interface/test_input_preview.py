"""Scénarios des règles de la pré-écoute d'une entrée audio, sans GStreamer
(https://github.com/dascritch/machincast/issues/1015)."""

from collections.abc import Iterator

import pytest
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.configuration import Audio
from machincast.interface.audio_inputs import InputPreview
from machincast.interface.playback_port import End, PlaybackFailure
from tests.doubles.playback import InMemoryPlaybacks

scenarios("input_preview.feature")


class Bench:
	"""La pré-écoute, ses lectures en mémoire et ce qu'elle a dit."""

	def __init__(self) -> None:
		self.port = InMemoryPlaybacks(["studio"])
		self.preview = InputPreview(Audio(output="dummy", device=None, preview="casque"), port=self.port)
		self.refusal: str | None = None
		self.said: list[str] = []
		self.preview.stopped.connect(self.said.append)


@pytest.fixture
def bench(qtbot: QtBot) -> Iterator[Bench]:
	found = Bench()
	yield found
	found.preview.halt()


@given("un poste dont la seule entrée audio est « studio »")
def station(bench: Bench) -> None:
	assert not bench.preview.active()


@when(parsers.parse("la pré-écoute de l'entrée « {device} » est lancée"))
def play(bench: Bench, device: str) -> None:
	bench.refusal = bench.preview.play(device)


@when("la pré-écoute de l'entrée est arrêtée")
def halt(bench: Bench) -> None:
	bench.preview.halt()


@when("l'entrée se ferme")
def closes(bench: Bench) -> None:
	bench.port.opened[-1].arriving.append(End())
	bench.preview.read_off()


@when(parsers.parse("l'entrée échoue sur l'erreur « {message} »"))
def fails(bench: Bench, message: str) -> None:
	bench.port.opened[-1].failure = PlaybackFailure(message)
	bench.preview.read_off()


@then("la pré-écoute de l'entrée dure")
def lasts(bench: Bench) -> None:
	bench.preview.read_off()
	assert bench.preview.active()
	assert bench.port.opened[-1].state == "en lecture"


def _finished(bench: Bench) -> None:
	assert not bench.preview.active()
	assert bench.port.opened[-1].state == "fermée"


@then("la pré-écoute de l'entrée est finie, sans rien dire")
def finished_silently(bench: Bench) -> None:
	_finished(bench)
	assert bench.said == []


@then(parsers.parse("la pré-écoute de l'entrée est finie, et dit « {message} »"))
def finished_with(bench: Bench, message: str) -> None:
	_finished(bench)
	assert bench.said == [message]


@then(parsers.parse("la pré-écoute de l'entrée est refusée : « {message} »"))
def refused(bench: Bench, message: str) -> None:
	assert bench.refusal == message
	assert not bench.preview.active()
	assert bench.port.opened == []
