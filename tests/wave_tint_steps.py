"""Étapes partagées des scénarios de la forme d'onde teintée (https://github.com/dascritch/machincast/issues/807).

Chargé comme greffon pytest par tests/conftest.py : le cœur (tests/test_wave_tint.py) et le plugin
« rainbow_waveforms » mesurent les mêmes fichiers de sons purs, écrits dans le répertoire temporaire, et regardent la
même frise, essayée seule, hors de la fenêtre.
"""

from dataclasses import dataclass
from pathlib import Path

import pytest
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QWidget
from pytest_bdd import given, parsers, then
from pytestqt.qtbot import QtBot

from machincast.interface.timeline import Timeline, WaveShape
from tests.sounds import generate_tones

DELAY = 5000
"""Millisecondes laissées à GStreamer pour ce qui arrive « bientôt »."""
HEIGHT = 100
"""Points de la frise, en hauteur ; sa ligne médiane est à la moitié."""
DOMINANCE = 40
"""Ce dont une primaire domine les autres, sur 255, pour que la couleur soit dite rouge, verte ou bleue."""


@dataclass
class Trial:
	parent: QWidget
	directory: Path
	shape: WaveShape | None = None


@pytest.fixture
def trial(qtbot: QtBot, tmp_path: Path) -> Trial:
	parent = QWidget()
	qtbot.addWidget(parent)
	return Trial(parent, tmp_path)


def timeline_of(trial: Trial, width: int, duration: float) -> Timeline:
	"""La frise de la forme d'onde du scénario, à la largeur donnée."""
	timeline = Timeline(trial.parent)
	timeline.resize(width, HEIGHT)
	timeline.display(None, duration)
	timeline.show_shape(trial.shape)
	return timeline


def dominant(colour: QColor) -> str:
	"""La primaire qui domine une couleur des deux autres, rouge, vert ou bleu ; « jaune » quand le rouge et le vert se
	partagent la dominance ; sinon « aucune »."""
	red, green, blue = colour.red(), colour.green(), colour.blue()
	if (red - blue >= DOMINANCE) and (green - blue >= DOMINANCE) and (abs(red - green) < DOMINANCE):
		return "jaune"
	channels = {"rouge": red, "vert": green, "bleu": blue}
	ranked = sorted(channels, key=channels.__getitem__, reverse=True)
	if channels[ranked[0]] - channels[ranked[1]] >= DOMINANCE:
		return ranked[0]
	return "aucune"


# ─── Étant donné ───────────────────────────────────────────


@given(parsers.parse("la forme d'onde d'un son pur de {pitch:d} Hz, de 1 seconde, en cours de calcul"))
def pure_shape(trial: Trial, pitch: int) -> None:
	path = generate_tones(trial.directory / "pur.flac", ((1.0, float(pitch)),))
	trial.shape = WaveShape(path, 1.0)
	trial.shape.start()


@given("la forme d'onde de sons purs de 1 seconde chacun, de 100 Hz, de 1000 Hz puis de 8000 Hz, en cours de calcul")
def three_tones_shape(trial: Trial) -> None:
	path = generate_tones(trial.directory / "trois.flac", ((1.0, 100.0), (1.0, 1000.0), (1.0, 8000.0)))
	trial.shape = WaveShape(path, 3.0)
	trial.shape.start()


@given(
	"la forme d'onde d'un fichier de deux sons purs mêlés, de 100 Hz et de 1000 Hz, de 1 seconde, en cours de calcul"
)
def mixed_shape(trial: Trial) -> None:
	path = generate_tones(trial.directory / "mele.flac", ((1.0, 100.0, 1000.0),))
	trial.shape = WaveShape(path, 1.0)
	trial.shape.start()


@given("la forme d'onde est bientôt complète")
def full(trial: Trial, qtbot: QtBot) -> None:
	shape = trial.shape
	assert shape is not None

	def reached() -> bool:
		shape.read_off()
		return shape.finished

	qtbot.waitUntil(reached, timeout=DELAY)
	assert shape.error is None


# ─── Alors ─────────────────────────────────────────────────


@then(
	parsers.parse(
		"dessinée sur une frise de {width:d} points, la forme d'onde est rouge de 0 à 1 seconde,"
		" verte de 1 à 2 secondes, puis bleue de 2 à 3 secondes"
	)
)
def tinted(trial: Trial, width: int) -> None:
	timeline = timeline_of(trial, width, 3.0)
	image = timeline.grab().toImage()
	seen = []
	for second in (0.5, 1.5, 2.5):
		seen.append(dominant(image.pixelColor(round(timeline.seconds_to_x(second)), HEIGHT // 2)))
	assert seen == ["rouge", "vert", "bleu"], seen


@then(parsers.parse("dessinée sur une frise de {width:d} points, la forme d'onde est jaune"))
def yellow(trial: Trial, width: int) -> None:
	timeline = timeline_of(trial, width, 1.0)
	image = timeline.grab().toImage()
	assert dominant(image.pixelColor(round(timeline.seconds_to_x(0.5)), HEIGHT // 2)) == "jaune"


@then("la frise de cette forme d'onde teintée dessine le niveau moyen par-dessus les crêtes, plus foncé")
def tinted_mean(trial: Trial) -> None:
	"""Les mêmes opacités que le gris : au milieu, le niveau moyen sur les crêtes ; plus haut, les crêtes seules, plus
	claires ; au-dessus, le fond."""
	timeline = timeline_of(trial, 300, 3.0)
	image = timeline.grab().toImage()
	x = round(timeline.seconds_to_x(0.5))
	background = image.pixelColor(x, 3).lightness()
	mean = image.pixelColor(x, HEIGHT // 2).lightness()
	# La crête monte à mi-hauteur au-dessus du milieu (0,5 de 48 points), le niveau moyen à 0,35.
	peak = image.pixelColor(x, HEIGHT // 2 - 21).lightness()
	assert mean < peak < background, (mean, peak, background)
