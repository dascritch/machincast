"""Scénarios des formes d'onde arc-en-ciel (https://github.com/dascritch/machincast/issues/807).

Le plugin s'abonne au point « interface.wave_tint » des plugins chargés (machincast.plugins.active), que
tests/conftest.py remet à vide après chaque scénario. La couleur d'une colonne s'essaie seule ; la frise, avec les
fichiers de sons purs et les pas de tests/wave_tint_steps.py, que partage le cœur.
"""

from types import SimpleNamespace
from typing import Any

import machincast_spectrum_wave
from PySide6.QtGui import QColor
from pytest_bdd import given, parsers, scenarios, then, when
from tests.sounds import generate_tones
from tests.timeline_drawing import drawn_image
from tests.wave_tint_steps import HEIGHT, Trial, dominant, timeline_of

from conftest import PLUGIN
from machincast import plugins
from machincast.interface import wave_tint
from machincast.interface.timeline import WaveShape
from machincast.interface.wave_gstreamer import GStreamerWaves

scenarios(str(PLUGIN / "tests" / "features" / "spectrum_wave.feature"))

TEXT = QColor(51, 51, 51)
"""La couleur du texte, celle du dessin sans plugin."""


class _Plugin:
	"""Un plugin chargé, abonné aux points du binaire, ou qui note seulement ses abonnements."""

	def __init__(self, executable: str, noted: list[str] | None = None) -> None:
		self.context = SimpleNamespace(executable=executable)
		self.noted = noted

	def on(self, point: str, function: Any) -> None:
		if self.noted is not None:
			self.noted.append(point)
			return
		plugins.active().points.subscribe("spectrum_wave", point, function)


class Column:
	"""La couleur de la colonne que le scénario regarde."""

	colour = QColor()


def _level(text: str) -> float:
	return float(text.replace(",", "."))


@given("le plugin des formes d'onde arc-en-ciel, chargé dans Machin interface")
def loaded() -> None:
	machincast_spectrum_wave.register(_Plugin("Machin_interface"))  # type: ignore[arg-type]


@when(parsers.parse("les niveaux d'une colonne sont {low}, {middle} et {high}"))
def levels(low: str, middle: str, high: str) -> None:
	tint = wave_tint.asked()
	assert tint is not None
	Column.colour = tint.colour([_level(low), _level(middle), _level(high)], TEXT)


@then("le plugin s'abonne au point « interface.wave_tint » dans Machin interface")
def subscribes() -> None:
	noted: list[str] = []
	machincast_spectrum_wave.register(_Plugin("Machin_interface", noted))  # type: ignore[arg-type]
	assert noted == ["interface.wave_tint"]


@then("il ne s'abonne à aucun point dans Machin player")
def not_in_the_player() -> None:
	noted: list[str] = []
	machincast_spectrum_wave.register(_Plugin("Machin_player", noted))  # type: ignore[arg-type]
	assert noted == []


@then("les bandes demandées sont de 0 à 100 Hz, de 100 Hz à 1 kHz et de 1 à 20 kHz")
def bands() -> None:
	tint = wave_tint.asked()
	assert tint is not None
	assert tint.bands == ((0.0, 100.0), (100.0, 1000.0), (1000.0, 20000.0))


def _close(first: QColor, second: QColor) -> bool:
	return (
		(abs(first.red() - second.red()) <= 1)
		and (abs(first.green() - second.green()) <= 1)
		and (abs(first.blue() - second.blue()) <= 1)
	)


@then(
	parsers.parse(
		"la colonne est de teinte {hue:d} degrés, pour {share:d} % de couleur pleine et le reste de la couleur du texte"
	)
)
def tint(hue: int, share: int) -> None:
	full = QColor.fromHsv(hue, 255, 255)
	part = share / 100
	expected = QColor.fromRgbF(
		TEXT.redF() * (1 - part) + full.redF() * part,
		TEXT.greenF() * (1 - part) + full.greenF() * part,
		TEXT.blueF() * (1 - part) + full.blueF() * part,
	)
	assert _close(Column.colour, expected), (Column.colour.getRgb(), expected.getRgb())


@then("la colonne est de la couleur du texte")
def as_text() -> None:
	assert _close(Column.colour, TEXT), Column.colour.getRgb()


@given("la forme d'onde d'un fichier de deux sons purs mêlés, de 50 Hz et de 500 Hz, de 1 seconde, en cours de calcul")
def mixed_shape(trial: Trial) -> None:
	path = generate_tones(trial.directory / "mele.flac", ((1.0, 50.0, 500.0),))
	trial.shape = WaveShape(path, 1.0)
	trial.shape.start(GStreamerWaves())


@then(parsers.parse("dessinée sur une frise de {width:d} points, la forme d'onde est jaune"))
def yellow(trial: Trial, width: int) -> None:
	timeline = timeline_of(trial, width, 1.0)
	image = drawn_image(timeline)
	assert dominant(image.pixelColor(round(timeline.seconds_to_x(0.5)), HEIGHT // 2)) == "jaune"
