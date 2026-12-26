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
		self.went_out = False
		"""Le moniteur a été sans niveaux après une relève : le VU-mètre s'est éteint."""

	def listening(self) -> InMemoryListening:
		return self.port.opened[-1]

	def turn(self, *, gives: bool) -> None:
		"""Une relève, 50 ms après la précédente."""
		self.instant += INTERVAL
		current = self.monitor.listening
		if isinstance(current, InMemoryListening):
			current.arriving = {True: [SOUND], False: []}[gives]
		self.monitor.read_off()
		self.went_out = (self.went_out) or (self.monitor.levels == [])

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


@given("un prochain port qui tarde à donner du son")
def slow_replacement(bench: Bench) -> None:
	bench.port.arriving = []


@given(parsers.parse("un prochain port qui se ferme en disant « {problem} »"))
def closing_replacement(bench: Bench, problem: str) -> None:
	bench.port.problem = problem


@given("un poste qui n'ouvre plus aucun port")
def no_replacement(bench: Bench) -> None:
	bench.port.refusal = "Indisponible : serveur audio saturé"


# ─── Quand ─────────────────────────────────────────────────


@when("le prochain port donne du son")
def replacement_gives(bench: Bench) -> None:
	bench.listening().arriving = [SOUND]
	bench.monitor.read_off()


@when(
	parsers.re(
		r"le port (?:ne )?donne (?P<rhythm>tous ses relevés|aucun relevé|\w+ relevés? sur \w+)"
		r" pendant (?P<seconds>[\d,]+) secondes?"
	)
)
def give(bench: Bench, rhythm: str, seconds: str) -> None:
	for turn in range(_turns(seconds)):
		bench.turn(gives=RHYTHMS[rhythm](turn))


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


@then("le VU-mètre ne s'est jamais éteint")
def never_out(bench: Bench) -> None:
	assert not bench.went_out


@then("le moniteur ne rouvrira pas le port")
def will_not_reopen(bench: Bench) -> None:
	assert not bench.monitor.planned_retry()


@then(parsers.re(r"(?P<count>\d+) écoutes? (?:a|ont) été ouvertes?$"))
def opened(bench: Bench, count: str) -> None:
	assert len(bench.port.opened) == int(count)


@then(parsers.re(r"(?P<count>\d+) écoutes ont été ouvertes, (?P<open_>une seule|\d+) (?:l'est|le sont) encore"))
def still_open(bench: Bench, count: str, open_: str) -> None:
	opened(bench, count)
	assert [listening.closed for listening in bench.port.opened].count(False) == int(open_.replace("une seule", "1"))
