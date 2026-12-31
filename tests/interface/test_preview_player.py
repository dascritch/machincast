"""Scénarios des règles du lecteur de la pré-écoute, sans GStreamer (https://github.com/dascritch/machincast/issues/1015).

Aucune étape n'attend : le scénario fait passer le temps et relève la lecture, à la place de l'horloge et du minuteur.
"""

from pathlib import Path

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from machincast.configuration import Audio
from machincast.interface.playback_port import PlaybackFailure
from machincast.interface.preview_player import Player, Source
from machincast.interface.timeline import Plan
from machincast.interface.transition_rules import tone
from tests.doubles.playback import InMemoryPlayback, InMemoryPlaybacks

scenarios("preview_player.feature")

STATES = {"en lecture": "playing", "en pause": "paused", "à l'arrêt": "stopped"}


class Bench:
	"""Le lecteur, ses lectures en mémoire et son horloge."""

	def __init__(self) -> None:
		self.port = InMemoryPlaybacks()
		self.now = 0.0
		self.player = Player("dummy", "casque", port=self.port)
		self.player.clock = lambda: self.now

	def last(self) -> InMemoryPlayback:
		return self.port.opened[-1]


def _seconds(text: str) -> float:
	return float(text.replace(",", "."))


@pytest.fixture
def bench() -> Bench:
	return Bench()


def _load_file(bench: Bench, directory: Path, duration: float, plan: Plan | None = None) -> None:
	path = directory / "sonore.flac"
	path.write_bytes(b"")
	bench.port.duration = duration
	bench.player.load(Source("Café à minuit", str(path), stream=False, duration=duration, plan=plan))


# ─── Étant donné ───────────────────────────────────────────


@given("un lecteur de pré-écoute, sur des lectures en mémoire")
def player_in_memory(bench: Bench) -> None:
	assert not bench.player.active()


@given("une prochaine lecture sans aucun son")
def one_silent(bench: Bench) -> None:
	bench.port.silent_openings = 1


@given(parsers.parse("{count:d} prochaines lectures sans aucun son"))
def silent(bench: Bench, count: int) -> None:
	bench.port.silent_openings = count


@given(parsers.parse("un fichier de {duration:d} secondes"))
def file(bench: Bench, tmp_path: Path, duration: int) -> None:
	_load_file(bench, tmp_path, float(duration))


@given(
	parsers.parse(
		"un fichier de {duration:d} secondes, joué à l'antenne de {start:d} à {end:d} secondes, avec des fondus de"
		" {fade:d} secondes"
	)
)
def planned_file(bench: Bench, tmp_path: Path, duration: int, start: int, end: int, fade: int) -> None:
	plan = Plan(
		float(duration),
		start_silence=float(start),
		end_silence=float(duration - end),
		removed_silences=True,
		start_crossfade=float(fade),
		end_crossfade=float(fade),
		entry_position="starts",
		output_position="ends",
	)
	_load_file(bench, tmp_path, float(duration), plan)


@given("l'écoute comme à l'antenne")
def as_on_air(bench: Bench) -> None:
	bench.player.as_on_air = True


@given(parsers.re(r"un flux à l'adresse « (?P<address>[^»]+) »(?:, de secours « (?P<fallback>[^»]+) »)?$"))
def stream(bench: Bench, address: str, fallback: str | None) -> None:
	fallbacks: tuple[str, ...] = ()
	if fallback is not None:
		fallbacks = (fallback,)
	bench.player.load(Source("Le direct", address, stream=True, duration=None, fallback_urls=fallbacks))


@given(parsers.parse("un son calculé de {duration:d} secondes"))
def computed(bench: Bench, duration: int) -> None:
	sound = tone(400, 0, duration).samples
	bench.player.load(Source("Enchaînement", "Enchaînement", stream=True, duration=None, sound=sound))


@given("l'antenne d'une sortie PipeWire")
def on_air_monitored(bench: Bench) -> None:
	on_air = Audio(output="pipewire", device="antenne", preview="casque")
	bench.player.load(Source("Antenne", "Antenne", stream=True, duration=None, on_air=on_air))


@given("l'antenne d'une sortie ALSA, sans boucle")
def on_air_without_monitoring(bench: Bench) -> None:
	on_air = Audio(output="alsa", device="hw:0", preview="casque")
	bench.player.load(Source("Antenne", "Antenne", stream=True, duration=None, on_air=on_air))


# ─── Quand ─────────────────────────────────────────────────


@when("le lecteur est en lecture")
@when("le lecteur est lancé")
def play(bench: Bench) -> None:
	bench.player.read()
	bench.player.read_off()


@when("le lecteur est en pause")
def pause(bench: Bench) -> None:
	bench.player.read()
	bench.player.pause()


@when(parsers.re(r"(?P<seconds>[\d,]+) secondes? passe(?:nt)?"))
def time_passes(bench: Bench, seconds: str) -> None:
	bench.now = round(bench.now + _seconds(seconds), 3)
	bench.player.read_off()


@when(parsers.re(r"je demande la position (?P<position>\d+) secondes?"))
def ask_position(bench: Bench, position: str) -> None:
	bench.player.put_to(float(position))


@when(parsers.re(r"la lecture arrive à (?P<position>\d+) secondes?"))
def reaches(bench: Bench, position: str) -> None:
	bench.last().head = float(position)
	bench.player.read_off()


@when(parsers.parse("la lecture échoue : « {message} », réponse « {status} »"))
def fails(bench: Bench, message: str, status: str) -> None:
	bench.last().failure = PlaybackFailure(message, status)
	bench.player.read_off()


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.re(r"(?P<count>\d+|aucune) lectures? (?:a été ouverte|ont été ouvertes|n'a été ouverte)"))
def openings(bench: Bench, count: str) -> None:
	assert len(bench.port.opened) == int(count.replace("aucune", "0"))


@then(parsers.parse("la première est fermée, et la dernière {state}"))
def relaunched(bench: Bench, state: str) -> None:
	assert (bench.port.opened[0].state, bench.last().state) == ("fermée", state)


@then("la dernière lecture est fermée")
def closed(bench: Bench) -> None:
	assert bench.last().state == "fermée"


@then(parsers.parse("la dernière lecture joue « {address} »"))
def played(bench: Bench, address: str) -> None:
	assert (bench.last().sound, bench.last().state) == (address, "en lecture")


@then(parsers.parse("le lecteur est {state}, sans erreur"))
def without_error(bench: Bench, state: str) -> None:
	assert (bench.player.state, bench.player.error) == (STATES[state], None)


@then(parsers.parse("le lecteur est à l'arrêt, sur l'erreur « {error} »"))
def stopped_on(bench: Bench, error: str) -> None:
	assert (bench.player.state, bench.player.error) == ("stopped", error)


@then("le lecteur est à l'arrêt, sur une erreur")
def stopped_on_error(bench: Bench) -> None:
	assert bench.player.state == "stopped"
	assert bench.player.error is not None


@then(parsers.parse("le lecteur annonce « {notice} »"))
def announces(bench: Bench, notice: str) -> None:
	assert bench.player.notice == notice


@then("le lecteur n'annonce rien")
def announces_nothing(bench: Bench) -> None:
	assert bench.player.notice is None


@then(parsers.re(r"le lecteur joue à (?P<position>\d+) secondes?"))
def plays_at(bench: Bench, position: str) -> None:
	assert (bench.player.state, bench.player.position()) == ("playing", float(position))


@then(parsers.parse("la lecture est à {volume:d} % de son volume"))
def at_volume(bench: Bench, volume: int) -> None:
	assert bench.last().volume == pytest.approx(volume / 100)
