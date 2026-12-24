"""Scénarios de la frise de la pré-écoute d'un fichier (https://github.com/dascritch/machincast/issues/224).

La frise s'essaie seule, hors de la fenêtre de pré-écoute : un plan donné par le scénario, sans base, et pour la forme
d'onde, un fichier de test décodé par GStreamer. Ses positions demandées sont notées.
"""

import re
import threading
import time
from dataclasses import dataclass, field
from datetime import timedelta
from pathlib import Path

import pytest
from PySide6.QtCore import QPoint, QRectF, Qt
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QWidget
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.configuration import Crossfades
from machincast.interface import timeline as timeline_module
from machincast.interface.timeline import STEP_WITHOUT_DURATION, Gst, Plan, Timeline, WaveShape, sound_plan
from machincast.interface.zebra import VISIBLE, contrast
from tests.categories import HATCHINGS
from tests.sounds import SOUND_FILES
from tests.timeline_drawing import drawn_image, settle

scenarios("timeline.feature")

DELAY = 5000
"""Millisecondes laissées à GStreamer pour ce qui arrive « bientôt »."""


def seconds(text: str) -> float:
	return float(text.replace(",", ".").removesuffix(" s"))


def optional(text: str) -> timedelta | None:
	"""« 0,5 s », ou « aucun » : pas de silence détecté de ce côté, NULL en base."""
	if text == "aucun":
		return None
	return timedelta(seconds=seconds(text))


@dataclass
class Trial:
	parent: QWidget
	plan: Plan | None = None
	timeline: Timeline | None = None
	requested_list: list[float] = field(default_factory=list)
	shape: WaveShape | None = None
	ongoing_to_returned: bool = False
	mouse: int = 0
	bus: "EndlessBus | None" = None
	measured: list[int] = field(default_factory=list)
	began: float = 0.0
	took: float = 0.0
	read_off_result: bool = False
	"""Où la souris est, en points depuis la gauche de la frise."""
	"""Le calcul n'était pas fini quand demarrer a rendu la main."""

	def the_timeline(self) -> Timeline:
		if self.timeline is None:
			assert self.plan is not None
			self.timeline = Timeline(self.parent)
			self.timeline.resize(400, 72)
			self.timeline.display(self.plan, self.plan.duration)
			self.timeline.placed.connect(self.requested_list.append)
		return self.timeline


@pytest.fixture
def trial(qtbot: QtBot) -> Trial:
	parent = QWidget()
	qtbot.addWidget(parent)
	return Trial(parent)


# ─── Étant donné ───────────────────────────────────────────


@given(
	parsers.re(
		r"un fichier de (?P<duration>[\d,]+) s, aux silences de (?P<start>[\d,]+ s|aucun) au début"
		r" et (?P<end>[\d,]+ s|aucun) à la fin, (?P<removed_list>retirés|joués) à l'antenne, (?P<crossfades>.+)"
	)
)
def file(trial: Trial, duration: str, start: str, end: str, removed_list: str, crossfades: str) -> None:
	defects = Crossfades()
	sound_start: timedelta | None = timedelta(0)
	sound_end: timedelta | None = timedelta(0)
	setting = re.fullmatch(r"aux crossfades de (?P<cd>[\d,]+) s au début et (?P<cf>[\d,]+) s à la fin", crossfades)
	if setting is not None:
		sound_start = timedelta(seconds=seconds(setting["cd"]))
		sound_end = timedelta(seconds=seconds(setting["cf"]))
	default = re.fullmatch(
		r"aux crossfades non paramétrés, par défaut de (?P<cd>[\d,]+) s au début et absent à la fin", crossfades
	)
	if default is not None:
		sound_start, sound_end = None, None
		defects = Crossfades(start=timedelta(seconds=seconds(default["cd"])))
	assert (crossfades == "sans crossfade") or (setting is not None) or (default is not None), crossfades
	trial.plan = sound_plan(
		timedelta(seconds=seconds(duration)),
		optional(start),
		optional(end),
		detection_silences=removed_list == "retirés",
		start_crossfade=sound_start,
		end_crossfade=sound_end,
		defects=defects,
		audited=True,
	)


@given(parsers.parse("un fichier de {duration} s jamais audité, sans crossfade"))
def never_audited(trial: Trial, duration: str) -> None:
	trial.plan = sound_plan(
		timedelta(seconds=seconds(duration)),
		None,
		None,
		detection_silences=False,
		start_crossfade=timedelta(0),
		end_crossfade=timedelta(0),
		defects=Crossfades(),
		audited=False,
	)


@given(parsers.parse("la frise large de {width:d} points"))
def width(trial: Trial, width: int) -> None:
	trial.the_timeline().resize(width, 72)


@given(parsers.parse("la tête de lecture de la frise à {position} secondes"))
def head(trial: Trial, position: str) -> None:
	trial.the_timeline().put_head(seconds(position))


@given(parsers.parse("la forme d'onde du fichier de test « {file} », de {duration:d} secondes, en cours de calcul"))
def ongoing_shape(trial: Trial, file: str, duration: int) -> None:
	trial.shape = WaveShape(SOUND_FILES / file, float(duration))
	trial.shape.start()
	trial.ongoing_to_returned = not trial.shape.finished


@given(parsers.parse("la forme d'onde du fichier de test « {file} », de durée inconnue, en cours de calcul"))
def shape_without_duration(trial: Trial, file: str) -> None:
	"""Une mesure toutes les STEP_WITHOUT_DURATION secondes (https://github.com/dascritch/machincast/issues/567)."""
	trial.shape = WaveShape(SOUND_FILES / file, None)
	trial.shape.start()


@given("la forme d'onde d'un fichier qui n'est pas un sonore, en cours de calcul")
def unreadable_shape(trial: Trial, tmp_path: Path) -> None:
	fake = tmp_path / "faux.flac"
	fake.write_text("Ceci n'est pas un sonore.\n" * 200, encoding="utf-8")
	trial.shape = WaveShape(fake, 2.0)
	trial.shape.start()


# ─── Quand ─────────────────────────────────────────────────


def _point(timeline: Timeline, x: int) -> QPoint:
	return QPoint(x, timeline.height() // 2)


@when(parsers.parse("je clique sur la frise à {x:d} points"))
def click(trial: Trial, qtbot: QtBot, x: int) -> None:
	timeline = trial.the_timeline()
	qtbot.mouseClick(timeline, Qt.MouseButton.LeftButton, pos=_point(timeline, x))


@when(parsers.parse("j'appuie sur la frise à {departure:d} points, puis glisse jusqu'à {arrival:d} points"))
def slide(trial: Trial, qtbot: QtBot, departure: int, arrival: int) -> None:
	timeline = trial.the_timeline()
	qtbot.mousePress(timeline, Qt.MouseButton.LeftButton, pos=_point(timeline, departure))
	qtbot.mouseMove(timeline, _point(timeline, arrival))
	trial.mouse = arrival


@when("je relâche la frise")
def release(trial: Trial, qtbot: QtBot) -> None:
	timeline = trial.the_timeline()
	qtbot.mouseRelease(timeline, Qt.MouseButton.LeftButton, pos=_point(timeline, trial.mouse))


@when(parsers.re(r"je tape la flèche (?P<direction>droite|gauche) sur la frise"))
def arrow(trial: Trial, qtbot: QtBot, direction: str) -> None:
	key = {"droite": Qt.Key.Key_Right, "gauche": Qt.Key.Key_Left}[direction]
	qtbot.keyClick(trial.the_timeline(), key)


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.parse("la frise joue le fichier de {de} à {a} seconde"))
def part(trial: Trial, de: str, a: str) -> None:
	assert trial.plan is not None
	assert trial.plan.part() == pytest.approx((seconds(de), seconds(a)))


@then(parsers.parse("la frise résume « {text} »"))
def summary(trial: Trial, text: str) -> None:
	assert trial.plan is not None
	assert trial.plan.summary() == text


@then("la frise ne montre aucune zone")
def no_area(trial: Trial) -> None:
	assert trial.plan is not None
	assert trial.plan.areas() == []


@then("la frise montre les zones :")
def areas(trial: Trial, datatable: list[list[str]]) -> None:
	assert trial.plan is not None
	fetched_list = []
	for area in trial.plan.areas():
		fetched_list.append(
			[
				area.name,
				f"{area.start:.2f}".replace(".", ","),
				f"{area.end:.2f}".replace(".", ","),
				HATCHINGS[area.hatching],
				area.tooltip,
			]
		)
	row_list = []
	for row in datatable[1:]:
		cell_list = []
		for cell in row:
			cell_list.append(cell.strip())
		row_list.append(cell_list)
	assert fetched_list == row_list


@then(parsers.parse("l'infobulle de la frise à {x:d} points est « {text} »"))
def tooltip(trial: Trial, x: int, text: str) -> None:
	assert trial.the_timeline().tooltip_to(x) == text


@then(parsers.parse("« Début joué » place la lecture à {start} seconde, et « Fin jouée » à {end} seconde"))
def markers(trial: Trial, start: str, end: str) -> None:
	assert trial.plan is not None
	assert trial.plan.start_marker() == pytest.approx(seconds(start))
	assert trial.plan.end_marker() == pytest.approx(seconds(end))


@then(parsers.parse("à {position} seconde, le volume de l'écoute comme à l'antenne est de {volume:d} %"))
def volume(trial: Trial, position: str, volume: int) -> None:
	assert trial.plan is not None
	assert trial.plan.volume(seconds(position)) == pytest.approx(volume / 100)


@then(parsers.re(r"la frise a demandé la position (?P<position>[\d,]+) secondes?"))
def requested(trial: Trial, position: str) -> None:
	assert trial.requested_list, "aucune position demandée"
	assert trial.requested_list[-1] == pytest.approx(seconds(position), abs=0.01)


@then("la frise n'a demandé aucune position")
def requested_nothing(trial: Trial) -> None:
	assert trial.requested_list == []


@then(parsers.parse("la tête de lecture de la frise est à {position} seconde"))
def head_to(trial: Trial, position: str) -> None:
	head = trial.the_timeline().head
	assert head is not None
	assert head == pytest.approx(seconds(position), abs=0.01)


@then("l'interface a rendu la main avant la fin du calcul")
def main_rendering(trial: Trial) -> None:
	assert trial.ongoing_to_returned


def _read_off_until(qtbot: QtBot, shape: WaveShape, condition: str) -> None:
	def reached() -> bool:
		shape.read_off()
		return bool(getattr(shape, condition))

	qtbot.waitUntil(reached, timeout=DELAY)


@given("la forme d'onde est bientôt complète")
@then("la forme d'onde est bientôt complète")
def full(trial: Trial, qtbot: QtBot) -> None:
	assert trial.shape is not None
	_read_off_until(qtbot, trial.shape, "finished")
	assert trial.shape.error is None


@then(parsers.parse("la forme d'onde est silencieuse de {de} à {a} seconde, et de {of_2} à {has_2} secondes"))
def silent(trial: Trial, de: str, a: str, of_2: str, has_2: str) -> None:
	assert trial.shape is not None
	for start, end in ((de, a), (of_2, has_2)):
		amplitudes = trial.shape.amplitudes(seconds(start), seconds(end))
		assert (amplitudes) and (max(amplitudes) < 0.01), amplitudes


@then(parsers.parse("la forme d'onde est sonore de {de} à {a} seconde, à mi-hauteur"))
def sound(trial: Trial, de: str, a: str) -> None:
	assert trial.shape is not None
	amplitudes = trial.shape.amplitudes(seconds(de), seconds(a))
	assert amplitudes, amplitudes
	for amplitude in amplitudes:
		assert 0.4 <= amplitude <= 0.6, amplitudes


@then(
	parsers.parse(
		"le niveau moyen de la forme d'onde est de {level} de {de} à {a} seconde, et nul de {of_2} à {has_2} seconde"
	)
)
def mean_level(trial: Trial, level: str, de: str, a: str, of_2: str, has_2: str) -> None:
	shape = trial.shape
	assert shape is not None
	assert len(shape.means) == len(shape.peaks)
	means = shape.means_between(seconds(de), seconds(a))
	assert means, means
	for mean in means:
		assert abs(mean - seconds(level)) < 0.03, means
	silences = shape.means_between(seconds(of_2), seconds(has_2))
	assert (silences) and (max(silences) < 0.01), silences


@then(
	parsers.parse("dessinée sur une frise de {width:d} points, le niveau moyen reste sous les crêtes, en chaque point")
)
def mean_under_peaks(trial: Trial, width: int) -> None:
	timeline = Timeline(trial.parent)
	timeline.resize(width, 40)
	timeline.display(None, 2.0)
	timeline.show_shape(trial.shape)
	peaks, means = timeline.columns(), timeline.medium_columns()
	assert len(peaks) == len(means)
	every_one = True
	for mean, peak in zip(means, peaks, strict=True):
		if not (mean <= peak):
			every_one = False
			break
	assert every_one
	assert max(means) > 0.3


@then("la frise de cette forme d'onde dessine le niveau moyen par-dessus les crêtes, plus foncé")
def drawn_mean(trial: Trial) -> None:
	"""Au milieu de la frise, sur la ligne médiane, le niveau moyen ; près du bord haut de la partie sonore, la crête
	seule, plus claire."""
	timeline = Timeline(trial.parent)
	timeline.resize(400, 100)
	timeline.display(None, 2.0)
	timeline.show_shape(trial.shape)
	image = drawn_image(timeline)
	background = image.pixelColor(200, 3).lightness()
	mean = image.pixelColor(200, 50).lightness()
	# La crête monte à mi-hauteur au-dessus du milieu (0,5 de 48 points), le niveau moyen à 0,35.
	peak = image.pixelColor(200, 50 - 21).lightness()
	assert mean < peak < background, (mean, peak, background)


@then("la forme d'onde est bientôt indisponible")
def unavailable(trial: Trial, qtbot: QtBot) -> None:
	assert trial.shape is not None
	_read_off_until(qtbot, trial.shape, "error")


@then(parsers.parse("la frise de cette forme d'onde dit « {start} » suivi de l'erreur de GStreamer"))
def remark(trial: Trial, start: str) -> None:
	assert trial.shape is not None
	timeline = Timeline(trial.parent)
	timeline.display(None, 2.0)
	timeline.show_shape(trial.shape)
	text = timeline.remark()
	assert text.startswith(f"{start} "), text
	assert text != f"{start} ", text
	# Le calcul s'arrête sur l'erreur : rien ne reste en cours.
	assert trial.shape.finished


@then(
	parsers.parse(
		"dessinée sur une frise de {width:d} points, la forme d'onde couvre chaque point de {de} à {a} seconde,"
		" sans trou"
	)
)
def without_hole(trial: Trial, width: int, de: str, a: str) -> None:
	"""Des mesures plus larges qu'un point : chacune remplit tous les points qu'elle couvre."""
	assert trial.shape is not None
	timeline = Timeline(trial.parent)
	timeline.resize(width, 72)
	timeline.display(None, 2.0)
	timeline.show_shape(trial.shape)
	columns = timeline.columns()
	left, right = round(timeline.seconds_to_x(seconds(de))), round(timeline.seconds_to_x(seconds(a)))
	every_one = True
	for height in columns[left:right]:
		if not (height > 0.4):
			every_one = False
			break
	assert every_one, columns[left:right]


@then("la frise de cette forme d'onde se dessine pareil, active ou inactive")
def same(trial: Trial) -> None:
	"""Inactive, à l'arrêt, la frise ne se grise pas : sa forme d'onde, ses silences et ses fondus gardent leurs
	couleurs."""
	assert trial.shape is not None
	timeline = Timeline(trial.parent)
	timeline.resize(400, 72)
	timeline.display(
		sound_plan(
			timedelta(seconds=2),
			timedelta(seconds=0.5),
			timedelta(seconds=0.5),
			detection_silences=True,
			start_crossfade=timedelta(seconds=0.2),
			end_crossfade=timedelta(seconds=0.3),
			defects=Crossfades(),
			audited=True,
		),
		2.0,
	)
	timeline.show_shape(trial.shape)
	active = drawn_image(timeline)
	timeline.setEnabled(False)
	inactive = drawn_image(timeline)
	assert active == inactive


@when(parsers.parse("la frise a pour légende « {text} »"))
def legend(trial: Trial, text: str) -> None:
	trial.the_timeline().show_legend(text)


@then("la légende de la frise est centrée, sur un fond qui l'entoure")
def centred_legend(trial: Trial) -> None:
	"""Calculée à part du dessin (https://github.com/dascritch/machincast/issues/230) : le fond, centré sur la frise,
	contient le texte, et tient dans la frise."""
	timeline = trial.the_timeline()
	background = timeline.legend_background()
	assert background is not None
	centre = QRectF(timeline.rect()).center()
	assert abs(background.center().x() - centre.x()) <= 1, (background, centre)
	assert abs(background.center().y() - centre.y()) <= 1, (background, centre)
	# La légende mêle deux polices : ses chiffres dans celle des décomptes (https://github.com/dascritch/machincast/issues/732).
	width, height = timeline.legend_size()
	assert (background.width() > width) and (background.height() > height), (background, width, height)
	assert QRectF(timeline.rect()).contains(background), (background, timeline.rect())


def _count_renders(timeline: Timeline, monkeypatch: pytest.MonkeyPatch) -> list[int]:
	"""Les dessins de la forme d'onde, que chaque peinture ne refait qu'à besoin."""
	renders: list[int] = []
	true_render = timeline_module.draw_chunk

	def render(*args: object) -> object:
		renders.append(1)
		return true_render(*args)  # type: ignore[arg-type]

	monkeypatch.setattr(timeline_module, "draw_chunk", render)
	return renders


@then("dessinée, puis repeinte la tête déplacée, la forme d'onde n'est dessinée qu'une fois")
def drawn_once(trial: Trial, monkeypatch: pytest.MonkeyPatch) -> None:
	assert trial.shape is not None
	timeline = Timeline(trial.parent)
	timeline.resize(400, 40)
	timeline.display(None, None)
	timeline.show_shape(trial.shape)
	trial.timeline = timeline
	renders = _count_renders(timeline, monkeypatch)
	settle(timeline)
	timeline.put_head(0.5)
	settle(timeline)
	timeline.put_head(1.0)
	settle(timeline)
	assert renders == [1]


@then("redessinée à une autre largeur, la forme d'onde est dessinée une fois de plus")
def drawn_again(trial: Trial, monkeypatch: pytest.MonkeyPatch) -> None:
	timeline = trial.the_timeline()
	renders = _count_renders(timeline, monkeypatch)
	timeline.resize(300, 40)
	settle(timeline)
	settle(timeline)
	assert renders == [1]


@then(
	"la frise dessinée en deux fois, à la moitié des mesures puis à toutes, ne dessine la seconde fois que les colonnes"
	" nouvelles, comme une frise dessinée d'un coup"
)
def drawn_in_chunks(trial: Trial, monkeypatch: pytest.MonkeyPatch) -> None:
	shape = trial.shape
	assert shape is not None
	peaks, means = list(shape.peaks), list(shape.means)
	whole = Timeline(trial.parent)
	whole.resize(400, 40)
	whole.display(None, 2.0)
	whole.show_shape(shape)
	expected = drawn_image(whole)
	chunked = Timeline(trial.parent)
	chunked.resize(400, 40)
	chunked.display(None, 2.0)
	shape.peaks, shape.means = peaks[: len(peaks) // 2], means[: len(means) // 2]
	chunked.show_shape(shape)
	settle(chunked)
	firsts: list[int] = []
	true_draw = timeline_module.draw_chunk

	def draw(drawing: timeline_module.Drawing) -> timeline_module.Drawn:
		firsts.append(drawing.first)
		return true_draw(drawing)

	monkeypatch.setattr(timeline_module, "draw_chunk", draw)
	shape.peaks, shape.means = peaks, means
	image = drawn_image(chunked)
	assert len(firsts) == 1
	assert firsts[0] >= 150, firsts
	assert image == expected


class EndlessBus:
	"""Un bus qui reçoit une mesure à chaque lecture, sans jamais se vider : le décodage va plus vite que la relève."""

	def __init__(self, level: Gst.Element) -> None:
		self.level = level
		self.read = 0

	def pop(self) -> Gst.Message:
		self.read += 1
		return Gst.Message.new_element(self.level, Gst.Structure.new_empty("level"))


class EndlessPipeline:
	def __init__(self, bus: EndlessBus) -> None:
		self.bus = bus

	def get_bus(self) -> EndlessBus:
		return self.bus


@given("une forme d'onde dont le décodage poste des mesures sans fin")
def endless_shape(trial: Trial) -> None:
	Gst.init(None)
	shape = WaveShape(SOUND_FILES / "silences.flac", None)
	level = Gst.ElementFactory.make("level", "niveau")
	assert level is not None
	trial.bus = EndlessBus(level)
	shape._level = level

	def measure(_structure: object) -> bool:
		shape.peaks.append(0.5)
		shape.means.append(0.25)
		return True

	shape._measure = measure  # type: ignore[method-assign]
	shape._pipeline = EndlessPipeline(trial.bus)  # type: ignore[assignment]
	trial.shape = shape


@when(parsers.parse("la forme d'onde est relevée, avec un budget de {milliseconds:d} ms"))
def read_off_with_budget(trial: Trial, milliseconds: int) -> None:
	assert trial.shape is not None
	trial.shape.read_budget = milliseconds / 1000
	trial.measured = [len(trial.shape.peaks)]
	trial.began = time.perf_counter()
	trial.read_off_result = trial.shape.read_off()
	trial.took = time.perf_counter() - trial.began
	trial.measured.append(len(trial.shape.peaks))


@then("la relève rend la main en moins d'une seconde, avec des mesures lues")
def read_off_returns(trial: Trial) -> None:
	assert trial.read_off_result
	assert trial.took < 1, trial.took
	assert trial.measured[1] > trial.measured[0] >= 0


@then("la relève suivante lit d'autres mesures")
def read_off_goes_on(trial: Trial) -> None:
	assert trial.shape is not None
	assert trial.shape.read_off()
	assert len(trial.shape.peaks) > trial.measured[1]


@then(
	"la frise dont le dessin de la forme d'onde est bloqué se peint tout de suite, et le dessin ne se fait pas dans le"
	" fil de l'interface"
)
def painted_while_drawing(trial: Trial, monkeypatch: pytest.MonkeyPatch) -> None:
	assert trial.shape is not None
	release = threading.Event()
	threads: list[int] = []
	true_draw = timeline_module.draw_chunk

	def blocked(drawing: timeline_module.Drawing) -> timeline_module.Drawn:
		threads.append(threading.get_ident())
		release.wait(timeout=10)
		return true_draw(drawing)

	monkeypatch.setattr(timeline_module, "draw_chunk", blocked)
	timeline = Timeline(trial.parent)
	timeline.resize(400, 100)
	timeline.display(None, 2.0)
	timeline.show_shape(trial.shape)
	trial.timeline = timeline
	began = time.monotonic()
	timeline.grab()
	timeline.grab()
	took = time.monotonic() - began
	try:
		assert took < 1.0, took
		assert timeline.is_drawing()
		limit = time.monotonic() + 5.0
		while (not threads) and (time.monotonic() < limit):
			time.sleep(0.005)
	finally:
		release.set()
	assert threads
	assert threading.get_ident() not in threads


@then("le dessin débloqué arrive, et la frise le montre")
def drawn_after_release(trial: Trial) -> None:
	timeline = trial.the_timeline()
	image = drawn_image(timeline)
	assert not timeline.is_drawing()
	assert image.pixelColor(200, 50).lightness() < image.pixelColor(200, 3).lightness()


@then("la forme d'onde a lu la durée de 2 secondes dans le fichier, et a mesuré au pas que cette durée donne")
def duration_read(trial: Trial) -> None:
	shape = trial.shape
	assert shape is not None
	assert shape.duration is not None
	assert abs(shape.duration - 2.0) < 0.1, shape.duration
	assert shape.step != STEP_WITHOUT_DURATION, shape.step
	assert abs(len(shape.peaks) - 2.0 / shape.step) <= 10, len(shape.peaks)


@then(
	"la frise de cette forme d'onde, sans durée donnée, garde la proportion de ce qui est mesuré : à la moitié des"
	" mesures, la moitié de sa largeur"
)
def proportion_kept(trial: Trial) -> None:
	shape = trial.shape
	assert shape is not None
	whole = list(shape.peaks)
	timeline = Timeline(trial.parent)
	timeline.resize(400, 40)
	timeline.display(None, None)
	shape.peaks, shape.means = whole[: len(whole) // 2], shape.means[: len(whole) // 2]
	timeline.show_shape(shape)
	expected = len(shape.peaks) * shape.step / 2.0 * 400
	assert abs(len(timeline.columns()) - expected) <= 2, (len(timeline.columns()), expected)


@then(
	"la frise d'une forme d'onde de 3600 secondes en cours de calcul n'est redessinée qu'à chaque minute de sonore"
	" mesurée, et une dernière fois à la fin"
)
def refreshed_each_minute(trial: Trial, monkeypatch: pytest.MonkeyPatch) -> None:
	shape = WaveShape(Path("demonstration"), 3600.0)
	# Une mesure toutes les 2,4 secondes : 25 mesures font une minute.
	timeline = Timeline(trial.parent)
	timeline.resize(400, 40)
	timeline.display(None, 3600.0)
	timeline.show_shape(shape)
	renders = _count_renders(timeline, monkeypatch)

	def arrive(count: int) -> None:
		shape.peaks += [0.5] * count
		shape.means += [0.3] * count

	arrive(1)
	settle(timeline)
	assert renders == [1], "le premier dessin vient dès la première mesure"
	arrive(10)
	settle(timeline)
	assert renders == [1], "10 mesures font 24 secondes : pas de nouveau dessin"
	arrive(20)
	settle(timeline)
	assert renders == [1, 1], "31 mesures font plus d'une minute depuis le premier dessin"
	arrive(5)
	settle(timeline)
	assert renders == [1, 1], "5 mesures font 12 secondes"
	shape.finished = True
	settle(timeline)
	assert renders == [1, 1, 1], "la fin du calcul dessine le dernier morceau"


def _head_pixels(timeline: Timeline, row: int) -> list[int]:
	"""Les points de la ligne qui ont la couleur de la tête de lecture."""
	colour = timeline.palette().color(QPalette.ColorGroup.Normal, QPalette.ColorRole.Highlight).name()
	image = timeline.grab().toImage()
	found = []
	for x in range(image.width()):
		if image.pixelColor(x, row).name() == colour:
			found.append(x)
	return found


@then("la tête de lecture de la frise se voit, sur la ligne médiane, tout près du bord gauche")
def head_visible_at_start(trial: Trial) -> None:
	timeline = trial.the_timeline()
	found = _head_pixels(timeline, timeline.height() // 2)
	assert (found) and (min(found) <= 3), found


@then("la tête de lecture mise en évidence de la frise est plus épaisse que l'ordinaire")
def emphasized_head(trial: Trial) -> None:
	timeline = trial.the_timeline()
	ordinary = _head_pixels(timeline, timeline.height() // 2)
	timeline.emphasize_head(emphasis=True)
	emphasized = _head_pixels(timeline, timeline.height() // 2)
	assert len(emphasized) > len(ordinary) >= 1, (ordinary, emphasized)


@then("la forme d'onde, dessinée sur une frise puis montrée sur une autre de même taille, n'est dessinée qu'une fois")
def drawn_once_for_two(trial: Trial, monkeypatch: pytest.MonkeyPatch) -> None:
	assert trial.shape is not None
	first, second = Timeline(trial.parent), Timeline(trial.parent)
	for timeline in (first, second):
		timeline.resize(400, 40)
		timeline.display(None, 2.0)
	first.show_shape(trial.shape)
	renders = _count_renders(first, monkeypatch)
	expected = drawn_image(first)
	assert renders == [1]
	second.show_shape(trial.shape)
	second.grab()
	assert not second.is_drawing()
	assert renders == [1]
	assert second.grab().toImage() == expected


def _shown_on_another(
	trial: Trial, monkeypatch: pytest.MonkeyPatch, first_width: int, second_width: int
) -> tuple[Timeline, list[int]]:
	"""La forme d'onde, dessinée sur une frise, puis montrée sur une autre d'une autre largeur."""
	assert trial.shape is not None
	first, second = Timeline(trial.parent), Timeline(trial.parent)
	first.resize(first_width, 40)
	second.resize(second_width, 40)
	for timeline in (first, second):
		timeline.display(None, 2.0)
	first.show_shape(trial.shape)
	renders = _count_renders(first, monkeypatch)
	drawn_image(first)
	second.show_shape(trial.shape)
	second.grab()
	return second, renders


@then(
	parsers.parse(
		"la forme d'onde dessinée sur une frise de {first:d} points s'étire, sans nouveau dessin, sur une frise de {second:d} points"
	)
)
def stretched_on_another(trial: Trial, monkeypatch: pytest.MonkeyPatch, first: int, second: int) -> None:
	other, renders = _shown_on_another(trial, monkeypatch, first, second)
	assert not other.is_drawing()
	assert renders == [1]
	assert other.grab().toImage().width() == second


@then(
	parsers.parse(
		"la forme d'onde dessinée sur une frise de {first:d} points est redessinée sur une frise de {second:d} points"
	)
)
def drawn_again_on_another(trial: Trial, monkeypatch: pytest.MonkeyPatch, first: int, second: int) -> None:
	other, renders = _shown_on_another(trial, monkeypatch, first, second)
	assert other.is_drawing()


# ─── En cours de calcul (https://github.com/dascritch/machincast/issues/1010) ───


@given(parsers.parse("une forme d'onde de silence, de {duration:d} secondes, en cours de calcul"))
def silent_shape(trial: Trial, duration: int) -> None:
	trial.shape = WaveShape(Path("silence"), float(duration))


def _computed(trial: Trial) -> Timeline:
	"""La frise de la forme d'onde du scénario, à jour."""
	assert trial.shape is not None
	if trial.timeline is None:
		trial.timeline = Timeline(trial.parent)
		trial.timeline.resize(400, 72)
		trial.timeline.display(None, trial.shape.duration)
		trial.timeline.show_shape(trial.shape)
	settle(trial.timeline)
	return trial.timeline


def _measure_up_to(trial: Trial, share: float) -> None:
	assert (trial.shape is not None) and (trial.shape.duration is not None)
	count = round(trial.shape.duration * share / trial.shape.step)
	trial.shape.peaks[:] = [0.0] * count
	trial.shape.means[:] = [0.0] * count


@when("la moitié de la forme d'onde est mesurée")
def half_measured(trial: Trial) -> None:
	"""D'un coup : la frise ne se redessine, sinon, que toutes les minutes de sonore."""
	_measure_up_to(trial, 0.5)


@when("toute la forme d'onde est mesurée, et son calcul fini")
def all_measured(trial: Trial) -> None:
	_measure_up_to(trial, 1)
	assert trial.shape is not None
	trial.shape.finished = True


@then(parsers.parse("le quadrillage de la frise la couvre de {start:d} à {end:d} points"))
def covered_by_grid(trial: Trial, start: int, end: int) -> None:
	timeline = _computed(trial)
	assert (timeline.awaited(), timeline.width()) == (start, end)
	_grid_only_from(timeline, start)


def _grid_only_from(timeline: Timeline, start: int) -> None:
	"""Sur une ligne sans rien d'autre que le fond ou le quadrillage : uni avant start, plusieurs couleurs après."""
	image = timeline.grab().toImage()
	row = timeline.height() // 4
	before = {image.pixelColor(x, row).name() for x in range(2, min(start, timeline.width() - 2))}
	after = {image.pixelColor(x, row).name() for x in range(start, timeline.width() - 2)}
	assert (len(before) <= 1) and ((len(after) > 1) == (start < timeline.width())), (before, after)


@then("la frise n'a pas de quadrillage")
def without_grid(trial: Trial) -> None:
	timeline = _computed(trial)
	assert timeline.awaited() is None
	if (trial.shape is not None) and (trial.shape.error is None):
		_grid_only_from(timeline, timeline.width())


@then(parsers.parse("l'infobulle de cette frise à {x:d} points est « {text} »"))
def computed_tooltip(trial: Trial, x: int, text: str) -> None:
	assert _computed(trial).tooltip_to(x) == text


@then(parsers.parse("l'infobulle de cette frise à {x:d} points finit par « {text} »"))
def end_of_tooltip(trial: Trial, x: int, text: str) -> None:
	assert _computed(trial).tooltip_to(x).split("\n")[1:] == [text]


@then(
	parsers.parse(
		"sur un fond {base} et un texte {text}, le quadrillage de la frise se distingue du fond, et ses croix de ses lignes"
	)
)
def legible_grid(trial: Trial, base: str, text: str) -> None:
	timeline = _computed(trial)
	palette = timeline.palette()
	palette.setColor(QPalette.ColorRole.Base, QColor(base))
	palette.setColor(QPalette.ColorRole.Text, QColor(text))
	timeline.setPalette(palette)
	image = timeline.grab().toImage()
	crossing = timeline_module.GRID_MAJOR // 2
	ground, line, cross = (
		image.pixelColor(x, y) for x, y in ((3, 3), (crossing, 13), (crossing, timeline.height() // 2))
	)
	assert ground.name() == base
	assert contrast(line, ground) >= VISIBLE
	assert contrast(cross, ground) >= 3 > contrast(line, ground)


@then(
	parsers.parse(
		"sur une frise haute de {height:d} points, la rangée de croix du milieu est à {middle:d} points du haut"
	)
)
def centred_grid(trial: Trial, height: int, middle: int) -> None:
	timeline = _computed(trial)
	timeline.resize(400, height)
	image = timeline.grab().toImage()
	# À deux points de la ligne marquée verticale, seules les branches des croix sont aussi foncées.
	beside = timeline_module.GRID_MAJOR // 2 + 2
	darkness = {y: 255 - image.pixelColor(beside, y).lightness() for y in range(2, height - 2)}
	rows = [y for y, dark in darkness.items() if dark == max(darkness.values())]
	assert middle in rows, rows
	assert all((y - middle) % timeline_module.GRID_MAJOR == 0 for y in rows), rows
