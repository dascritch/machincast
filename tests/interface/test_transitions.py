"""Scénarios de l'onglet « Enchaînements », sur les doublures de ses ports
(https://github.com/dascritch/machincast/issues/1006)."""

from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field, replace
from datetime import timedelta
from pathlib import Path

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.configuration import Audio, Crossfades
from machincast.interface import dialogs, preferences
from machincast.interface.on_air_repository import StoredPlan
from machincast.interface.playback_port import End, PlaybackFailure
from machincast.interface.preview_repository import StoredSource
from machincast.interface.sound_uses_repository import Relation
from machincast.interface.transition_pieces import TransitionPorts
from machincast.interface.transition_rules import EMPTY
from machincast.interface.transitions import Track, TransitionScreen
from tests.doubles.excerpts import InMemoryExcerpts
from tests.doubles.on_air import InMemoryOnAir
from tests.doubles.playback import InMemoryPlayback, InMemoryPlaybacks
from tests.doubles.preview import InMemoryPreview
from tests.doubles.sound_uses import InMemorySoundUses

scenarios("transitions.feature")

BANK = 7
FILE = StoredSource(False, None, None, None, None, None, None, None, False, None, None, True)
SIDE = r"(?P<side>du sortant|de l'entrant)"


def seconds(text: str) -> timedelta:
	return timedelta(seconds=float(text.replace(",", ".")))


@dataclass
class Bench:
	"""La base, le son et l'onglet d'un scénario."""

	directory: Path
	qtbot: QtBot
	sounds: InMemoryPreview = field(default_factory=InMemoryPreview)
	plans: InMemoryOnAir = field(default_factory=InMemoryOnAir)
	uses: InMemorySoundUses = field(default_factory=InMemorySoundUses)
	playbacks: InMemoryPlaybacks = field(default_factory=InMemoryPlaybacks)
	excerpts: InMemoryExcerpts = field(default_factory=InMemoryExcerpts)
	identifiers: dict[str, int] = field(default_factory=dict)
	chosen: list[int] = field(default_factory=list)
	"""Ce que rend la fenêtre du choix."""
	halted: list[bool] = field(default_factory=list)
	"""Les demandes d'arrêt de la fenêtre de pré-écoute."""
	messages: list[str] = field(default_factory=list)
	"""Les fenêtres d'information."""
	opened: TransitionScreen | None = None

	@property
	def screen(self) -> TransitionScreen:
		assert self.opened is not None
		return self.opened

	def choose(
		self, _parent: QWidget, category: str, _remark: str, _among: Sequence[int] | None = None, *, one: bool = False
	) -> list[int]:
		assert (category, one) == ("sound", True)
		return self.chosen

	def track(self, side: str) -> Track:
		if side.endswith("sortant"):
			return self.screen.outgoing
		return self.screen.incoming

	def settle(self) -> None:
		"""Attend que les extraits soient décodés, ou refusés."""
		tracks = (self.screen.outgoing, self.screen.incoming)
		self.qtbot.waitUntil(lambda: all((track.excerpt is not EMPTY) or (track.error != "") for track in tracks))
		self.screen._follow()

	@property
	def playback(self) -> InMemoryPlayback:
		return self.playbacks.opened[-1]


@pytest.fixture
def bench(tmp_path: Path, qtbot: QtBot) -> Iterator[Bench]:
	before = preferences.crossfades()
	bench = Bench(tmp_path, qtbot)
	yield bench
	if bench.opened is not None:
		bench.opened.shut_down()
	preferences.define(before)


# ─── La base ───────────────────────────────────────────────


@given(parsers.parse("les crossfades par défaut de {start} secondes au début et de {end} secondes à la fin"))
def default_crossfades(bench: Bench, start: str, end: str) -> None:
	preferences.define(Crossfades(start=seconds(start), end=seconds(end)))


@given(
	parsers.re(
		r"le fichier « (?P<title>[^»]+) » de (?P<duration>\d+) secondes, son crossfade de (?P<which>début|fin) de"
		r" (?P<fade>\d+) secondes?"
	)
)
def file(bench: Bench, title: str, duration: str, which: str, fade: str) -> None:
	path = bench.directory / f"{title}.flac"
	path.touch()
	identifier = len(bench.identifiers) + 1
	bench.identifiers[title] = identifier
	start = end = None
	if which == "début":
		start = seconds(fade)
	else:
		end = seconds(fade)
	bench.sounds.sounds[identifier] = replace(FILE, location=str(path), title=title, duration=seconds(duration))
	bench.plans.plans[(identifier, None)] = StoredPlan(seconds(duration), None, None, False, start, end, True, {}, ())
	bench.excerpts.durations[path] = float(duration)


@given(
	parsers.re(
		r"la banque « (?P<bank>[^»]+) » impose à « (?P<title>[^»]+) » un crossfade de début de (?P<fade>\d+) secondes?"
	)
)
def imposing_bank(bench: Bench, bank: str, title: str, fade: str) -> None:
	sound = bench.identifiers[title]
	bench.uses.related[sound] = [Relation("event", 1, "Matinale"), Relation("bank", BANK, bank)]
	own = bench.plans.plans[(sound, None)]
	bench.plans.plans[(sound, BANK)] = replace(own, bank_start_rule="forced", bank_start=seconds(fade))


@given(parsers.parse("« {title} » se joue sans ses silences, et n'en a pas au début"))
def without_silences(bench: Bench, title: str) -> None:
	key = (bench.identifiers[title], None)
	bench.plans.plans[key] = replace(bench.plans.plans[key], silence_detection=True)


@given(parsers.parse("le stream « {title} »"))
def stream(bench: Bench, title: str) -> None:
	bench.identifiers[title] = 99
	bench.sounds.sounds[99] = replace(FILE, stream=True, url="https://radio.example/direct", title=title)


@given(parsers.parse("le fichier de « {title} » n'est plus sur le disque"))
def missing_file(bench: Bench, title: str) -> None:
	(bench.directory / f"{title}.flac").unlink()


@given("la base ne répond plus")
def unreachable(bench: Bench) -> None:
	bench.sounds.error = "connexion perdue"


@when(parsers.re(r"le crossfade de fin de « (?P<title>[^»]+) » passe à (?P<fade>\d+) secondes?"))
def changed_card(bench: Bench, title: str, fade: str) -> None:
	key = (bench.identifiers[title], None)
	bench.plans.plans[key] = replace(bench.plans.plans[key], crossfade_end=seconds(fade))


# ─── L'onglet ──────────────────────────────────────────────


@given("l'onglet Enchaînements ouvert")
def opened(bench: Bench) -> None:
	ports = TransitionPorts(bench.sounds, bench.plans, bench.uses, bench.choose, bench.playbacks, bench.excerpts)
	bench.opened = TransitionScreen(ports, Audio(output="pipewire", device=None, preview="enceintes"))
	bench.opened.listening.connect(lambda: bench.halted.append(True))
	bench.qtbot.addWidget(bench.opened)
	bench.opened.show()


@when(parsers.re(r"le sonore « (?P<title>[^»]+) » est choisi pour (?P<side>le sortant|l'entrant)"))
def choice(bench: Bench, title: str, side: str) -> None:
	bench.chosen = [bench.identifiers[title]]
	bench.track(side).choose.click()


@when("le choix du sortant est abandonné")
def abandoned(bench: Bench) -> None:
	bench.chosen = []
	bench.screen.outgoing.choose.click()


@when(parsers.re(rf"le bouton « (?P<text>[^»]+) » {SIDE} est cliqué"))
def button(bench: Bench, text: str, side: str) -> None:
	bench.settle()
	(found,) = [one for one in bench.track(side).tones if one.text() == text]
	found.click()


@when(parsers.re(rf"les réglages « (?P<name>.+) » {SIDE} sont choisis"))
def settings(bench: Bench, name: str, side: str) -> None:
	box = bench.track(side).settings
	assert box.findText(name) >= 0, [box.itemText(index) for index in range(box.count())]
	box.setCurrentIndex(box.findText(name))


@when("les deux sonores sont permutés")
def swapped(bench: Bench) -> None:
	bench.screen.swap.click()


@when("l'onglet est relu")
def reread(bench: Bench) -> None:
	bench.screen.refresh()


@when(
	parsers.re(
		r"les crossfades par défaut passent à (?P<fade>\d+) secondes?, et la pré-écoute à la sortie « (?P<device>[^»]+) »"
	)
)
def service_settings(bench: Bench, fade: str, device: str) -> None:
	preferences.define(Crossfades(start=seconds(fade), end=seconds(fade)))
	bench.screen.change_audio(Audio(output="pipewire", device=None, preview=device))


@when("l'onglet est fermé")
def closed(bench: Bench) -> None:
	bench.screen.shut_down()


# ─── L'écoute ──────────────────────────────────────────────


@when(parsers.parse("l'écoute est réglée à {before:d} secondes avant et {after:d} secondes après"))
def around(bench: Bench, before: int, after: int) -> None:
	bench.screen.before.setValue(before)
	bench.screen.after.setValue(after)


@when("l'enchaînement est écouté")
def listened(bench: Bench) -> None:
	bench.settle()
	bench.screen.listen.click()


@when(parsers.parse("la lecture en est à {position:g} secondes"))
def progress(bench: Bench, position: float) -> None:
	bench.playback.head = position
	bench.screen._show_head()


@when("la lecture arrive au bout")
def ended(bench: Bench) -> None:
	bench.playback.arriving.append(End())
	bench.qtbot.waitUntil(lambda: not bench.screen.player.active())


@when("la lecture échoue")
def failed(bench: Bench) -> None:
	bench.playback.failure = PlaybackFailure("carte son débranchée")
	bench.qtbot.waitUntil(lambda: not bench.screen.player.active())


@when(parsers.re(rf"la piste {SIDE} est cliquée à (?P<position>\d+) secondes?"))
def clicked(bench: Bench, side: str, position: str) -> None:
	bench.settle()
	bench.track(side).lane.placed.emit(float(position))


@when("le fader du sortant est cliqué")
def touched(bench: Bench, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Là où la souris le trouverait : le fader laisse passer le clic à la mixette."""
	monkeypatch.setattr(dialogs, "inform", lambda _parent, _title, text: bench.messages.append(text))
	mixer = bench.screen.mixer
	at = mixer.outgoing.geometry().center()
	under = (mixer.childAt(at)) or (mixer)
	bench.qtbot.mouseClick(under, Qt.MouseButton.LeftButton, pos=under.mapFrom(mixer, at))


@when("l'écoute est arrêtée")
def stopped(bench: Bench) -> None:
	bench.screen.stop.click()


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.parse("le sortant est « {outgoing} » et l'entrant « {incoming} »"))
def names(bench: Bench, outgoing: str, incoming: str) -> None:
	assert (bench.screen.outgoing.name.text(), bench.screen.incoming.name.text()) == (outgoing, incoming)


@then(parsers.parse("l'entrant propose « {first} », « {second} », « {third} »"))
def offered(bench: Bench, first: str, second: str, third: str) -> None:
	box = bench.screen.incoming.settings
	assert [box.itemText(index) for index in range(box.count())] == [first, second, third]


@then(parsers.parse("l'entrant a les réglages « {name} »"))
def current_settings(bench: Bench, name: str) -> None:
	assert bench.screen.incoming.settings.currentText() == name


@then(parsers.parse("l'onglet dit « {text} »"))
def said(bench: Bench, text: str) -> None:
	bench.settle()
	assert text in bench.screen.message.text()


@then(parsers.parse("les pistes montrent « {outgoing} » secondes du sortant et « {incoming} » secondes de l'entrant"))
def views(bench: Bench, outgoing: str, incoming: str) -> None:
	shown = [bench.screen.outgoing.lane.view, bench.screen.incoming.lane.view]
	assert [f"{view.start:g} → {view.end:g}" for view in shown] == [outgoing, incoming]


@then("l'écoute est offerte")
def offered_listening(bench: Bench) -> None:
	bench.settle()
	assert (bench.screen.listen.isVisible()) and (bench.screen.listen.isEnabled())


@then("l'écoute n'est pas offerte")
def refused_listening(bench: Bench) -> None:
	bench.settle()
	assert not bench.screen.listen.isEnabled()


@then(parsers.parse("la sortie de pré-écoute joue un son de {duration:d} secondes"))
def playing(bench: Bench, duration: int) -> None:
	assert (bench.playback.destination.device, bench.playback.state) == ("enceintes", "en lecture")
	assert bench.playback.duration() == duration


@then(parsers.parse("la sortie « {device} » joue"))
def playing_on(bench: Bench, device: str) -> None:
	assert (bench.playback.destination.device, bench.playback.state) == (device, "en lecture")


@then("la fenêtre de pré-écoute a été priée de s'arrêter")
def asked_to_halt(bench: Bench) -> None:
	assert bench.halted == [True]


@then(
	parsers.re(
		r"les têtes de lecture sont à (?P<first>\d+) secondes du sortant et à (?P<second>-?\d+) secondes? de l'entrant"
	)
)
def heads(bench: Bench, first: str, second: str) -> None:
	bench.screen._show_head()
	assert (bench.screen.outgoing.lane.head, bench.screen.incoming.lane.head) == (float(first), float(second))


@then("les pistes n'ont plus de tête de lecture, et l'écoute est offerte")
def no_head(bench: Bench) -> None:
	assert (bench.screen.outgoing.lane.head, bench.screen.incoming.lane.head) == (None, None)
	assert bench.screen.listen.isVisible()


@then(parsers.parse("les faders sont à {outgoing:d} % et {incoming:d} %, et le cross-fader à {cross:d} %"))
def faders(bench: Bench, outgoing: int, incoming: int, cross: int) -> None:
	mixer = bench.screen.mixer
	assert [mixer.outgoing.value(), mixer.incoming.value(), mixer.cross.value()] == [outgoing, incoming, cross]


@then(parsers.parse("la mixette dit « {end} » du sortant et « {start} » de l'entrant"))
def times(bench: Bench, end: str, start: str) -> None:
	assert (bench.screen.ending.time.text(), bench.screen.starting.time.text()) == (end, start)


@then("les VU-mètres ne montrent rien")
def silent_meters(bench: Bench) -> None:
	assert [meter.levels for meter in bench.screen.mixer.meters] == [[], [], []]


@then(
	parsers.re(
		r"les VU-mètres (?P<loud>du sortant|de l'entrant) et du mélange montrent (?P<level>-\d+) dB, celui"
		r" (du sortant|de l'entrant) (?P<other>-\d+) dB"
	)
)
def meters(bench: Bench, loud: str, level: str, other: str) -> None:
	"""Dans l'ordre de la mixette : le sortant, le mélange, l'entrant ; un VU-mètre ne descend pas sous son plancher."""
	expected = [int(level), int(level), int(other)]
	if loud == "de l'entrant":
		expected.reverse()
	shown = [round(max(meter.FLOOR, *meter.levels)) for meter in bench.screen.mixer.meters]
	assert shown == expected


@then(parsers.parse("un message dit « {text} »"))
def message(bench: Bench, text: str) -> None:
	assert bench.messages == [text]


@then("la lecture est arrêtée")
def halted(bench: Bench) -> None:
	assert bench.playback.state == "fermée"
