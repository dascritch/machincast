"""Scénarios de l'onglet « Enchaînements », sur les doublures de ses ports
(https://github.com/dascritch/machincast/issues/1006)."""

import re
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import timedelta
from pathlib import Path
from typing import Any

import numpy
import pytest
from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication, QLabel, QWidget
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast import plugins
from machincast.configuration import Audio, Crossfades
from machincast.interface import dialogs, preferences
from machincast.interface.banks_repository import StoredBank
from machincast.interface.fine_settings_repository import Edge, StoredSettings
from machincast.interface.on_air_repository import StoredPlan
from machincast.interface.playback_port import End, PlaybackFailure
from machincast.interface.preview_repository import StoredSource
from machincast.interface.sound_uses_repository import Relation
from machincast.interface.transition_fields import SavingPorts
from machincast.interface.transition_pieces import TransitionPorts
from machincast.interface.transition_rules import EMPTY
from machincast.interface.transitions import Track, TransitionScreen
from machincast.interface.wave_tint import POINT, WaveTint
from machincast.plugins.repository import Unreachable
from machincast.shared.fades import RECEDE_LABELS
from tests.categories import inverted
from tests.doubles.banks import InMemoryBanks
from tests.doubles.excerpts import InMemoryExcerpts
from tests.doubles.on_air import InMemoryOnAir
from tests.doubles.playback import InMemoryPlayback, InMemoryPlaybacks
from tests.doubles.preview import InMemoryPreview
from tests.doubles.sound_uses import InMemorySoundUses

scenarios("transitions.feature")

BANK = 7
FILE = StoredSource(False, None, None, None, None, None, None, None, False, None, None, True)
SIDE = r"(?P<side>du sortant|de l'entrant)"
PRECISION = 0.02
"""Secondes : le centième des commandes, et l'épaisseur d'un point de la piste."""


def seconds(text: str) -> timedelta:
	return timedelta(seconds=float(text.replace(",", ".")))


class SavedSettings:
	"""Le port des réglages du sonore, sur les mêmes sonores que ceux que l'onglet relit."""

	def __init__(self) -> None:
		self.plans: dict[tuple[int, int | None], StoredPlan] = {}
		self.written: list[tuple[int, dict[str, object]]] = []
		self.without: dict[Edge, int] = {"start": 0, "end": 0}
		self.error = ""

	def stored(self, sound: int) -> StoredSettings | None:
		raise NotImplementedError

	def save(self, sound: int, columns: Mapping[str, Any], points: Mapping[str, object]) -> None:
		if self.error != "":
			raise Unreachable(self.error)
		self.written.append((sound, {**columns, **points}))
		own = self.plans[(sound, None)]
		self.plans[(sound, None)] = replace(
			own,
			**columns,
			properties=dict(filter(lambda item: item[1] is not None, {**own.properties, **points}.items())),
			edited_fields=(*own.edited_fields, *columns),
		)

	def measure_silences_again(self, sound: int) -> None:
		raise NotImplementedError

	def without_crossfade(self, edge: Edge) -> int:
		return self.without[edge]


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
	saved: SavedSettings = field(default_factory=SavedSettings)
	banks: InMemoryBanks = field(default_factory=InMemoryBanks)
	disk_error: str = ""
	silence_threshold: float = -40.0
	"""Celui des paramètres du service, en dB."""
	questions: list[str] = field(default_factory=list)
	"""Ce que les fenêtres de confirmation ont demandé."""
	identifiers: dict[str, int] = field(default_factory=dict)
	chosen: list[int] = field(default_factory=list)
	"""Ce que rend la fenêtre du choix."""
	halted: list[bool] = field(default_factory=list)
	"""Les demandes d'arrêt de la fenêtre de pré-écoute."""
	cards: list[int] = field(default_factory=list)
	"""Les fiches demandées."""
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

	def change_defaults(self, crossfades: Crossfades) -> None:
		"""Ce que fait la fenêtre : le fichier de configuration, puis l'interface."""
		if self.disk_error != "":
			raise OSError(self.disk_error)
		preferences.define(crossfades)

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
	bench.saved.plans = bench.plans.plans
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
@when("la base ne répond plus")
def unreachable(bench: Bench) -> None:
	bench.sounds.error = bench.saved.error = "connexion perdue"


@when(parsers.re(r"le crossfade de fin de « (?P<title>[^»]+) » passe à (?P<fade>\d+) secondes?"))
def changed_card(bench: Bench, title: str, fade: str) -> None:
	key = (bench.identifiers[title], None)
	bench.plans.plans[key] = replace(bench.plans.plans[key], crossfade_end=seconds(fade))


@given(
	parsers.re(
		r"« (?P<title>[^»]+) » est dans la banque « (?P<bank>[^»]+) », dont la règle est « (?P<rule>\w+) » avec"
		r" (?P<fade>\d+) secondes?"
	)
)
def bank_of(bench: Bench, title: str, bank: str, rule: str, fade: str) -> None:
	imposing_bank(bench, bank, title, fade)
	bench.banks.banks[BANK] = StoredBank(
		bank, None, "random", None, no_repeat=False, crossfade_start_rule=rule, crossfade_start=seconds(fade)
	)


@given(
	parsers.re(r"« (?P<title>[^»]+) » a (?P<start>\d+) seconde de silence au début et (?P<end>\d+) secondes à la fin")
)
def silences(bench: Bench, title: str, start: str, end: str) -> None:
	key = (bench.identifiers[title], None)
	bench.plans.plans[key] = replace(
		bench.plans.plans[key], detected_start=seconds(start), detected_end=seconds(end), silence_detection=True
	)


@given(parsers.parse("l'indexeur a mesuré {silence} secondes de silence à la fin de « {title} »"))
def measured_silence(bench: Bench, silence: str, title: str) -> None:
	key = (bench.identifiers[title], None)
	bench.plans.plans[key] = replace(bench.plans.plans[key], detected_end=seconds(silence), silence_detection=True)


@given(parsers.parse("{count:d} fichiers ne règlent pas leur crossfade de début"))
def unset(bench: Bench, count: int) -> None:
	bench.saved.without["start"] = count


@given(parsers.parse("un seuil de crête de {peaks:g} dB et un seuil de silence de {silence:g} dB"))
def global_levels(bench: Bench, peaks: float, silence: float) -> None:
	preferences.define(replace(preferences.crossfades(), peak_limit=peaks))
	bench.silence_threshold = silence


@given(parsers.parse("« {title} » est joué à {gain:g} dB par la normalisation du niveau"))
def normalized(bench: Bench, title: str, gain: float) -> None:
	_properties(bench, title, {"applied_gain": gain})


@given(parsers.parse("les fondus reculent « {rule} » par défaut"))
def receding(rule: str) -> None:
	preferences.define(replace(preferences.crossfades(), recede=inverted(RECEDE_LABELS)[rule]))


@given(parsers.parse("la fiche de « {title} » place son fade-out « {position} », à {point:g} secondes de la fin"))
def own_fade_out(bench: Bench, title: str, position: str, point: float) -> None:
	_properties(bench, title, {"fade_out_position": position, "fade_out_point": point})


@given(parsers.parse("« {title} » s'appelle « {name} »"))
def renamed(bench: Bench, title: str, name: str) -> None:
	sound = bench.identifiers[title]
	bench.sounds.sounds[sound] = replace(bench.sounds.sounds[sound], title=name)


@given(parsers.parse("un pic s'entend à {instant} secondes de la fin de « {title} »"))
def peak(bench: Bench, title: str, instant: str) -> None:
	_properties(bench, title, {"loudness": {"end_peaks": [-3.0], "end_from": seconds(instant).total_seconds()}})


def _properties(bench: Bench, title: str, properties: dict[str, Any]) -> None:
	key = (bench.identifiers[title], None)
	bench.plans.plans[key] = replace(bench.plans.plans[key], properties=properties)


@given("le fichier de configuration ne s'écrit pas")
def full_disk(bench: Bench) -> None:
	bench.disk_error = "disque plein"


# ─── L'onglet ──────────────────────────────────────────────


@given("l'onglet Enchaînements ouvert")
def opened(bench: Bench) -> None:
	ports = TransitionPorts(
		sounds=bench.sounds,
		plans=bench.plans,
		uses=bench.uses,
		saving=SavingPorts(bench.saved, bench.banks, bench.change_defaults),
		choose=bench.choose,
		playback=bench.playbacks,
		excerpts=bench.excerpts,
		silence_threshold=lambda: bench.silence_threshold,
	)
	bench.opened = TransitionScreen(ports, Audio(output="pipewire", device=None, preview="enceintes"))
	bench.opened.listening.connect(lambda: bench.halted.append(True))
	bench.opened.opened_card.connect(bench.cards.append)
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


@when(
	parsers.parse(
		"le seuil de crête passe à {peaks:g} dB, et le seuil de silence à {silence:g} dB, dans les paramètres du service"
	)
)
def changed_levels(bench: Bench, peaks: float, silence: float) -> None:
	global_levels(bench, peaks, silence)
	bench.screen.change_audio(Audio(output="pipewire", device=None, preview="enceintes"))


@when("l'onglet est fermé")
def closed(bench: Bench) -> None:
	bench.screen.shut_down()


# ─── Les réglages ──────────────────────────────────────────


@when(parsers.re(rf"la durée du fondu {SIDE} est réglée à (?P<fade>[\d,]+) secondes?"))
def tuned(bench: Bench, side: str, fade: str) -> None:
	bench.track(side).fields.side.duration.setValue(round(seconds(fade).total_seconds() * 10))


@when(parsers.re(rf"la lecture sans les silences {SIDE} est (?P<state>cochée|décochée)"))
def silences_ticked(bench: Bench, side: str, state: str) -> None:
	bench.track(side).fields.silences.setChecked(state == "cochée")


@when("les blocs sont côte à côte", target_fixture="blocks")
def side_by_side(bench: Bench) -> list[QRect]:
	bench.screen.resize(1300, 700)
	bench.qtbot.waitUntil(lambda: len({place.top() for place in _blocks(bench)}) == 1)
	return _blocks(bench)


def _blocks(bench: Bench) -> list[QRect]:
	return [block.geometry() for block in (bench.screen.ending, bench.screen.mixer, bench.screen.starting)]


@when(parsers.re(rf"le recul {SIDE} passe à « (?P<rule>[^»]+) »"))
def recede_set(bench: Bench, side: str, rule: str) -> None:
	box = bench.track(side).fields.recede
	box.setCurrentIndex(box.findText(rule))


@when(parsers.re(rf"le fondu {SIDE} est remis en auto"))
def back_to_automatic(bench: Bench, side: str) -> None:
	bench.track(side).fields.side.auto.click()


@when(parsers.re(rf"la position du fondu {SIDE} est « (?P<text>[^»]+) »"))
def fade_position(bench: Bench, side: str, text: str) -> None:
	position = bench.track(side).fields.side.position
	position.setCurrentIndex(position.findText(text))


@when(parsers.re(rf"la lecture {SIDE} est réglée à (?P<value>[\d,]+) secondes"))
def playback_bound(bench: Bench, side: str, value: str) -> None:
	bench.track(side).fields.side.silence.setValue(seconds(value).total_seconds())


@when("la fiche du sortant est demandée")
def card_clicked(bench: Bench) -> None:
	bench.screen.outgoing.card.click()


@when(parsers.re(rf"le fondu {SIDE} est (?P<state>coché|décoché)"))
def fade_ticked(bench: Bench, side: str, state: str) -> None:
	fade = bench.track(side).fields.side.fade
	if fade.isChecked() != (state == "coché"):
		fade.click()


@when(parsers.re(rf"les réglages enregistrés {SIDE} sont repris"))
def reverted(bench: Bench, side: str) -> None:
	bench.track(side).fields.revert.click()


@when(parsers.re(rf"le curseur du fondu {SIDE} est glissé à (?P<position>\d+) secondes"))
def slid(bench: Bench, side: str, position: str) -> None:
	_slide(bench, side, "fade_out", float(position))


@when(parsers.re(rf"la borne {SIDE} est glissée à (?P<position>[\d,]+) secondes?"))
def slid_bound(bench: Bench, side: str, position: str) -> None:
	_slide(bench, side, bench.track(side).fields.edge, seconds(position).total_seconds())


@when(parsers.re(rf"la borne {SIDE} est posée à (?P<position>[\d,]+) secondes"))
def dropped_bound(bench: Bench, side: str, position: str) -> None:
	"""À cette position exacte, que la souris ne vise qu'à un point près."""
	track = bench.track(side)
	track.lane.dropped_slider.emit(track.fields.edge, seconds(position).total_seconds())


def _slide(bench: Bench, side: str, name: str, position: float) -> None:
	"""Par la souris, de la place du curseur à cet instant de la piste."""
	bench.settle()
	lane = bench.track(side).lane
	points = [QPoint(round(lane.seconds_to_x(at)), 50) for at in (lane.sliders[name], position)]
	bench.qtbot.mousePress(lane, Qt.MouseButton.LeftButton, pos=points[0])
	bench.qtbot.mouseMove(lane, points[1])
	bench.qtbot.mouseRelease(lane, Qt.MouseButton.LeftButton, pos=points[1])


@when(
	parsers.re(
		rf"les réglages {SIDE} sont enregistrés par « (?P<text>[^»]+) »(?P<answer>|, et confirmés|, et abandonnés)$"
	)
)
def saved(bench: Bench, side: str, text: str, answer: str, monkeypatch: pytest.MonkeyPatch) -> None:
	def confirm(
		_parent: QWidget, _title: str, question: str, _button: str | None = None, cancel: str | None = None
	) -> bool:
		assert str(cancel).startswith("Annuler l'enregistrement ")
		bench.questions.append(question)
		return answer == ", et confirmés"

	monkeypatch.setattr(dialogs, "confirm_action", confirm)
	button = bench.track(side).fields.save
	assert (button.text(), button.isEnabled()) == (text, True)
	button.click()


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


@then(parsers.parse("l'onglet dit « {text} »"))
def said(bench: Bench, text: str) -> None:
	bench.settle()
	assert text in bench.screen.message.text()


@then(parsers.parse("les pistes montrent « {outgoing} » secondes du sortant et « {incoming} » secondes de l'entrant"))
def views(bench: Bench, outgoing: str, incoming: str) -> None:
	shown = [bench.screen.outgoing.lane.view, bench.screen.incoming.lane.view]
	assert [f"{view.start:g} → {view.end:g}" for view in shown] == [outgoing, incoming]


@then("rien n'est enregistré")
def nothing_saved(bench: Bench) -> None:
	assert (bench.saved.written, bench.questions) == ([], [])


@then(parsers.re(rf"le fondu {SIDE} va de (?P<start>[\d,]+) à (?P<end>[\d,]+) secondes"))
def placed_fade(bench: Bench, side: str, start: str, end: str) -> None:
	_entry, output = bench.track(side).plan.fades()
	expected = seconds(start).total_seconds(), seconds(end).total_seconds()
	assert output == pytest.approx(expected, abs=PRECISION)
	assert bench.track(side).lane.sliders["fade_out"] == pytest.approx(expected[0], abs=PRECISION)


@then(parsers.re(rf"la borne {SIDE} est (?P<exactly>exactement )?à (?P<position>[\d,]+) secondes?"))
def bound_at(bench: Bench, side: str, exactly: str | None, position: str) -> None:
	track = bench.track(side)
	found, expected = track.lane.sliders[track.fields.edge], seconds(position).total_seconds()
	assert found == pytest.approx(expected, abs={True: 1e-6, False: PRECISION}[exactly is not None])


@then(parsers.re(rf"le bloc {SIDE} ne montre que « (?P<names>[^»]+) »"))
def shown_settings(bench: Bench, side: str, names: str) -> None:
	fields = bench.track(side).fields
	controls = {
		"Lecture": fields.side.silence,
		"Fade": fields.side.fade,
		"Auto": fields.side.auto,
		"Point de fade": fields.side.point,
		"Position du fade": fields.side.position,
		"Durées de fade": fields.side.duration,
		"Recul du fade": fields.recede,
		"Toujours jouer sans les silences en début et en fin": fields.silences,
	}
	assert [name for name, control in controls.items() if control.isVisibleTo(fields)] == names.split(", ")
	labels = [label.text() for label in fields.findChildren(QLabel) if label.isVisibleTo(fields)]
	assert set(labels) & controls.keys() == set(names.split(", ")) - {"Auto", fields.silences.text()}


@then(parsers.re(r"(?P<side>le sortant|l'entrant) se joue sans ses silences"))
def plays_without_silences(bench: Bench, side: str) -> None:
	assert bench.track(side).fields.silences.isChecked()


@then("le sortant se joue jusqu'à sa borne, et se voile après elle")
def veiled(bench: Bench) -> None:
	"""La borne est celle de ce qui s'écoute, pas seulement du dessin."""
	lane, played = bench.screen.outgoing.lane, bench.screen.played.outgoing
	bound = lane.sliders["end"]
	assert played.origin + played.end == pytest.approx(bound)
	bench.settle()
	columns = [round(lane.seconds_to_x(bound + at)) for at in (-0.2, 0.2)]
	veiled = lane.grab().toImage()
	lane.frame(replace(lane.view, played=(lane.view.start, lane.view.end)))
	bare = lane.grab().toImage()
	darkened = [bare.pixelColor(x, 2).lightness() - veiled.pixelColor(x, 2).lightness() for x in columns]
	assert darkened[0] == 0 < darkened[1]


@then("chaque bloc contient le titre du sonore, sa fiche, son choix et celui de ses réglages, puis ses commandes")
def parts_of_block(bench: Bench) -> None:
	screen = bench.screen
	for block, track in ((screen.ending, screen.outgoing), (screen.starting, screen.incoming)):
		parts = (track.name, track.choose, track.fields)
		assert all(block.isAncestorOf(part) for part in (*parts, track.card, track.settings))
		heights = [part.mapTo(block, part.rect().topLeft()).y() for part in parts]
		assert heights == sorted(heights)


@then("les blocs restent côte à côte, de la même largeur")
def still_side_by_side(bench: Bench, blocks: list[QRect]) -> None:
	QApplication.processEvents()
	assert [(place.left(), place.top(), place.width()) for place in _blocks(bench)] == [
		(place.left(), place.top(), place.width()) for place in blocks
	]


@then(parsers.re(rf"le choix des réglages {SIDE} s'abrège, et donne son texte entier dans sa liste"))
def shortened_choice(bench: Bench, side: str) -> None:
	box = bench.track(side).settings
	box.showPopup()
	assert box.view().width() >= box.fontMetrics().horizontalAdvance(box.currentText()) > box.width()
	box.hidePopup()


@then("chaque piste ne montre que sa frise")
def bare_tracks(bench: Bench) -> None:
	for track in (bench.screen.outgoing, bench.screen.incoming):
		assert track.lane.geometry() == track.rect()


@then(parsers.re(rf"la piste {SIDE} montre le « (?P<name>[^»]+) » à (?P<amplitude>[\d,]+) de la pleine échelle"))
def level_shown(bench: Bench, side: str, name: str, amplitude: str) -> None:
	(found,) = [level.amplitude for level in bench.track(side).lane.levels if level.name == name]
	assert found == pytest.approx(float(amplitude.replace(",", ".")), abs=0.0005)


@then(parsers.re(rf"la piste {SIDE} ne montre aucun seuil"))
def no_level(bench: Bench, side: str) -> None:
	assert bench.track(side).lane.levels == ()


@then(parsers.re(rf"les barres {SIDE} ne se dessinent que (?P<where>après sa fin|avant son début)"))
def drawn_outside(bench: Bench, side: str, where: str) -> None:
	bench.settle()
	lane = bench.track(side).lane
	drawn = lane.grab().toImage()
	lane.show_levels(())
	bare = lane.grab().toImage()
	size = (drawn.height(), drawn.width(), 4)
	pixels, before = (numpy.frombuffer(image.constBits(), numpy.uint8).reshape(size) for image in (drawn, bare))
	columns = numpy.flatnonzero((pixels != before).any(axis=(0, 2)))
	bound = lane.seconds_to_x(lane.sliders[bench.track(side).fields.edge])
	spans = {"après sa fin": (bound, drawn.width() - 1), "avant son début": (0, bound)}
	assert (columns[0], columns[-1]) == pytest.approx(spans[where], abs=3)


@then(parsers.re(rf"le recul {SIDE} est « (?P<rule>[^»]+) »"))
def recede_shown(bench: Bench, side: str, rule: str) -> None:
	assert bench.track(side).fields.recede.currentText() == rule


@then(
	parsers.re(
		"(?P<which>les réglages enregistrés du sortant et de l'entrant peuvent se|aucun réglage n'est à) reprendre"
	)
)
def revertible(bench: Bench, which: str) -> None:
	tracks = (bench.screen.outgoing, bench.screen.incoming)
	assert [track.fields.revert.isEnabled() for track in tracks] == [which.startswith("les")] * 2


@then("la question ne parle pas du recul, et n'a pas de blanc en trop")
def recede_not_asked(bench: Bench) -> None:
	(question,) = bench.questions
	assert ("recul" not in question) and ("  " not in question)


@then(parsers.parse("les fondus reculent « {rule} » par défaut"))
def saved_recede(rule: str) -> None:
	assert RECEDE_LABELS[preferences.crossfades().recede] == rule


@then("l'onglet ne parle plus de la place du fondu")
def nothing_shortened(bench: Bench) -> None:
	assert "où se jouer" not in bench.screen.message.text()


@then(parsers.re(rf"le fondu {SIDE} est en auto"))
def automatic_fade(bench: Bench, side: str) -> None:
	assert bench.track(side).fields.side.auto.isChecked()


@then(parsers.re(rf"le fondu {SIDE} est réglé à la main, à (?P<shown>[\d,]+ s)"))
def own_fade(bench: Bench, side: str, shown: str) -> None:
	controls = bench.track(side).fields.side
	assert (controls.auto.isChecked(), controls.shown.text()) == (False, shown)


@then(parsers.re(r"le bouton de la fiche du sortant est actif, et celui de l'entrant inactif"))
def card_buttons(bench: Bench) -> None:
	buttons = bench.screen.outgoing.card, bench.screen.incoming.card
	assert [button.isEnabled() for button in buttons] == [True, False]
	assert not buttons[0].icon().isNull()


@then(parsers.parse("la fiche de « {title} » s'ouvre"))
def card_asked(bench: Bench, title: str) -> None:
	assert bench.cards == [bench.identifiers[title]]


@then(parsers.re(rf"les curseurs {SIDE} sont « (?P<names>[^»]+) »"))
def sliders(bench: Bench, side: str, names: str) -> None:
	assert ", ".join(sorted(bench.track(side).lane.sliders)) == names


@then(parsers.parse("« {title} » a été enregistré avec « {column} = {value} s »"))
def written(bench: Bench, title: str, column: str, value: str) -> None:
	assert bench.saved.written == [(bench.identifiers[title], {column: seconds(value)})]


@then(parsers.re(r"(?P<side>le sortant|l'entrant) a les réglages « (?P<name>.+) »"))
def current_settings(bench: Bench, side: str, name: str) -> None:
	assert bench.track(side).settings.currentText() == name


@then(parsers.parse("la question dit « {text} »"))
def asked(bench: Bench, text: str) -> None:
	(question,) = bench.questions
	assert text in question


@then(parsers.re(r"la règle de la banque « (?P<bank>[^»]+) » est « (?P<rule>\w+) » avec (?P<fade>\d+) secondes?"))
def rule_of(bench: Bench, bank: str, rule: str, fade: str) -> None:
	found = bench.banks.banks[BANK]
	assert (found.name, found.crossfade_start_rule, found.crossfade_start) == (bank, rule, seconds(fade))


@then(
	parsers.re(r"(?P<side>le sortant|l'entrant) (?P<state>s'enregistre|n'a rien à enregistrer) par « (?P<text>[^»]+) »")
)
def save_button(bench: Bench, side: str, state: str, text: str) -> None:
	button = bench.track(side).fields.save
	assert (button.text(), button.isEnabled()) == (text, state == "s'enregistre")


@then(parsers.parse("le crossfade de début par défaut est de {start:d} secondes, et celui de fin de {end:d} secondes"))
def now_by_default(start: int, end: int) -> None:
	found = preferences.crossfades()
	assert (found.start, found.end) == (seconds(str(start)), seconds(str(end)))


@then("aucun crossfade de début n'est réglé par défaut")
def no_default_start() -> None:
	assert preferences.crossfades().start is None


@then("rien n'est enregistré pour un sonore")
def no_sound_saved(bench: Bench) -> None:
	assert bench.saved.written == []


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


@then(
	parsers.re(
		r"une pilule dit « (?P<end>[^»]+) » à droite du sortant et « (?P<start>[^»]+) » à gauche de l'entrant, hors de ce"
		r" qui se joue"
	)
)
def pills(bench: Bench, end: str, start: str) -> None:
	outgoing, incoming = bench.screen.outgoing.lane, bench.screen.incoming.lane
	assert (outgoing.legend, incoming.legend) == (end, start)
	first, second = outgoing.legend_background(), incoming.legend_background()
	assert (first is not None) and (second is not None)
	assert outgoing.seconds_to_x(outgoing.sliders["end"]) < first.left() < first.right() < outgoing.width()
	assert 0 < second.left() < second.right() < incoming.seconds_to_x(incoming.sliders["start"])
	counters = [run for run, font in outgoing.legend_runs() if font.family() != outgoing.font().family()]
	assert counters == re.findall(r"[\d,]+", end)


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


# ─── La teinte d'un plugin (https://github.com/dascritch/machincast/issues/1280) ───

LOW_AND_HIGH = ((0.0, 700.0), (700.0, 20000.0))


@given("un plugin qui teinte en rouge sous 700 Hz, et en bleu au-dessus")
def tinting_plugin() -> None:
	def colour(levels: Sequence[float], text: QColor) -> QColor:
		if max(levels) == 0:
			return text
		return {True: QColor("red"), False: QColor("blue")}[levels[0] > levels[1]]

	plugins.active().points.subscribe("teinte", POINT, lambda _data: WaveTint(LOW_AND_HIGH, colour))


@given("un plugin dont la teinte échoue")
def failing_plugin() -> None:
	def colour(_levels: Sequence[float], _text: QColor) -> QColor:
		raise ValueError("teinte")

	plugins.active().points.subscribe("teinte", POINT, lambda _data: WaveTint(LOW_AND_HIGH, colour))


def _hue(track: Track, place: float) -> str:
	"""La couleur de la forme d'onde d'une piste, à cette part de sa largeur."""
	image = track.lane._shape_image(QColor("black"))
	shown = image.pixelColor(round(image.width() * place), image.height() // 2)
	assert shown.alpha() > 0, "aucune forme d'onde ici"
	return {(True, False): "rouge", (False, True): "bleue", (False, False): "grise"}[
		(shown.red() > shown.blue() + 100, shown.blue() > shown.red() + 100)
	]


def _hues(bench: Bench) -> tuple[str, str]:
	"""Celle du sortant avant l'enchaînement, et celle de l'entrant après."""
	bench.settle()
	return _hue(bench.screen.outgoing, 0.1), _hue(bench.screen.incoming, 0.9)


@then("les pistes sont grises")
def grey_tracks(bench: Bench) -> None:
	assert _hues(bench) == ("grise", "grise")


@then(parsers.parse("la piste du sortant est {outgoing} et celle de l'entrant {incoming}"))
def tinted_tracks(bench: Bench, outgoing: str, incoming: str) -> None:
	assert _hues(bench) == (outgoing, incoming)
