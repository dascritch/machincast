"""Scénarios des règles du calcul d'une forme d'onde, sans GStreamer
(https://github.com/dascritch/machincast/issues/1015)."""

from pathlib import Path

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from machincast.interface.timeline import WaveShape
from tests.doubles.waves import InMemoryWaves

scenarios("wave_shape.feature")


class Bench:
	"""Le fichier du sonore, son décodage en mémoire et sa forme d'onde."""

	def __init__(self, path: Path) -> None:
		self.path = path
		self.port = InMemoryWaves()
		self.shape = WaveShape(path, None)


@pytest.fixture
def bench(tmp_path: Path) -> Bench:
	path = tmp_path / "sonore.flac"
	path.write_bytes(b"")
	return Bench(path)


def _seconds(text: str) -> float | None:
	"""« de 30 s », « 2 s » ; None pour une durée que le texte ne donne pas."""
	for word in text.split():
		if word.isdigit():
			return float(word)
	return None


@given("un sonore, au décodage en mémoire")
def sound(bench: Bench) -> None:
	assert bench.path.is_file()


@given(parsers.re(r"le décodage dit que le fichier dure (?P<duration>.+)"))
def file_duration(bench: Bench, duration: str) -> None:
	bench.port.duration = _seconds(duration)


@given(parsers.parse("le décodage échoue en disant « {problem} »"))
def fails(bench: Bench, problem: str) -> None:
	bench.port.problem = problem


@given("le fichier du sonore a disparu")
def disappeared(bench: Bench) -> None:
	bench.path.unlink()


@when(parsers.re(r"la forme d'onde est calculée, pour une durée en base (?P<duration>.+)"))
def computed(bench: Bench, duration: str) -> None:
	bench.shape = WaveShape(bench.path, _seconds(duration))
	bench.shape.start(bench.port)
	while not bench.shape.finished:
		bench.shape.read_off()


@when("la forme d'onde est lancée, puis arrêtée")
def halted(bench: Bench) -> None:
	bench.shape = WaveShape(bench.path, 30.0)
	bench.shape.start(bench.port)
	bench.shape.halt()


@then(parsers.parse("elle est complète, avec {count:d} mesures de {step} secondes"))
def complete(bench: Bench, count: int, step: str) -> None:
	assert bench.shape.error is None
	assert (len(bench.shape.peaks), len(bench.shape.means)) == (count, count)
	assert bench.shape.step == pytest.approx(float(step.replace(",", ".")))
	assert bench.port.opened[-1].step == bench.shape.step


@then("son décodage est fermé")
def closed(bench: Bench) -> None:
	assert bench.port.opened[-1].closed


@then(parsers.parse("elle est indisponible : « {problem} »"))
def unavailable(bench: Bench, problem: str) -> None:
	assert bench.shape.error == problem


@then("elle est indisponible, et aucun décodage n'a été lancé")
def not_decoded(bench: Bench) -> None:
	assert bench.shape.error is not None
	assert bench.port.opened == []
