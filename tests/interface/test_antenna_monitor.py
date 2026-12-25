"""Scénarios des règles du moniteur de l'antenne, sans GStreamer (https://github.com/dascritch/machincast/issues/1015).

Le port est la doublure tests/doubles/levels.py. Aucune étape n'attend : l'horloge fictive avance d'une relève à la
suivante.
"""

from collections.abc import Callable, Iterator

import pytest
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.configuration import Audio
from machincast.interface.level_port import INTERVAL
from machincast.interface.monitor import Monitor
from tests.doubles.levels import SOUND, InMemoryLevels, InMemoryListening

scenarios("antenna_monitor.feature")

RHYTHMS: dict[str, Callable[[int], bool]] = {
	"tous ses relevés": lambda _turn: True,
	"aucun relevé": lambda _turn: False,
	"un relevé sur quatre": lambda turn: turn % 4 == 0,
	"trois relevés sur cinq": lambda turn: turn % 5 < 3,
	"neuf relevés sur dix": lambda turn: turn % 10 != 0,
}
"""Les relèves où le port donne un relevé."""


class Bench:
	"""Le moniteur, son port en mémoire et son horloge."""

	def __init__(self) -> None:
		self.instant = 0.0
		self.port = InMemoryLevels()
		audio = Audio(output="dummy", device=None, preview="casque")
		self.monitor = Monitor(audio, clock=lambda: self.instant, level_port=self.port)
		self.monitor.start()

	def listening(self) -> InMemoryListening:
		return self.port.opened[-1]

	def turn(self, *, gives: bool) -> None:
		"""Une relève, 50 ms après la précédente."""
		self.instant += INTERVAL
		self.listening().arriving = {True: [SOUND], False: []}[gives]
		self.monitor.read_off()

	def reopen(self) -> None:
		"""Le minuteur du réessai arrive à son terme."""
		assert self.monitor.planned_retry()
		self.monitor.start()


@pytest.fixture
def bench(qtbot: QtBot) -> Iterator[Bench]:
	found = Bench()
	yield found
	found.monitor.halt()


@given("un moniteur de l'antenne sur un port en mémoire")
def monitor_in_memory(bench: Bench) -> None:
	assert bench.monitor.active()


@given("un serveur audio qui ne libère plus les périphériques")
def stuck_server(bench: Bench) -> None:
	bench.listening().releasing = False


# ─── Quand ─────────────────────────────────────────────────


@when(
	parsers.re(
		r"le port (?:ne )?donne (?P<rhythm>tous ses relevés|aucun relevé|\w+ relevés? sur \w+)"
		r" pendant (?P<seconds>[\d,]+) secondes?"
	)
)
def give(bench: Bench, rhythm: str, seconds: str) -> None:
	for turn in range(_turns(seconds)):
		bench.turn(gives=RHYTHMS[rhythm](turn))


@when(parsers.re(r"le port, rouvert à chaque fois, donne un relevé sur quatre pendant (?P<seconds>\d+) secondes"))
def give_reopened(bench: Bench, seconds: str) -> None:
	for turn in range(_turns(seconds)):
		if not bench.monitor.active():
			bench.reopen()
		bench.turn(gives=turn % 4 == 0)


def _turns(seconds: str) -> int:
	return round(float(seconds.replace(",", ".")) / INTERVAL)


@when(parsers.parse("le port se ferme en disant « {problem} »"))
def fails(bench: Bench, problem: str) -> None:
	bench.listening().problem = problem
	bench.monitor.read_off()


@when("le moniteur rouvre le port")
def reopen(bench: Bench) -> None:
	bench.reopen()


@when("le serveur audio libère de nouveau les périphériques")
def server_releases(bench: Bench) -> None:
	bench.listening().releasing = True


@when("la session se met en veille")
def sleeps(bench: Bench) -> None:
	bench.monitor.pause()


@when("la session revient de veille")
def wakes(bench: Bench) -> None:
	bench.monitor.resume()


@when("l'antenne passe à la sortie ALSA")
def alsa(bench: Bench) -> None:
	bench.monitor.audio = Audio(output="alsa", device="hw:0", preview="casque")
	bench.monitor.start()


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.parse("le moniteur est disponible, avec {count:d} canaux"))
def available(bench: Bench, count: int) -> None:
	assert bench.monitor.unavailable is None
	assert bench.monitor.active()
	assert (len(bench.monitor.levels), len(bench.monitor.peaks)) == (count, count)


@then(parsers.parse("le moniteur dit « {text} »"))
def says(bench: Bench, text: str) -> None:
	assert bench.monitor.unavailable == text
	assert not bench.monitor.active()


@then("le moniteur n'a plus de niveaux, et rouvrira le port")
def will_reopen(bench: Bench) -> None:
	assert (bench.monitor.levels, bench.monitor.peaks) == ([], [])
	assert bench.monitor.planned_retry()


@then("le moniteur ne dit rien, et rouvrira le port")
def will_reopen_silently(bench: Bench) -> None:
	assert bench.monitor.unavailable is None
	assert bench.monitor.planned_retry()


@then("le moniteur ne rouvrira pas le port")
def will_not_reopen(bench: Bench) -> None:
	assert not bench.monitor.planned_retry()


@then(parsers.re(r"(?P<count>\d+) écoutes? (?:a|ont) été ouvertes?(?P<single>, une seule l'est encore)?$"))
def opened(bench: Bench, count: str, single: str | None) -> None:
	assert len(bench.port.opened) == int(count)
	if single is not None:
		assert [listening.closed for listening in bench.port.opened].count(False) == 1
