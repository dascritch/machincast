"""Scénarios de la forme d'onde teintée par un plugin (https://github.com/dascritch/machincast/issues/807).

Le plugin est imité par un abonné au point « interface.wave_tint » des plugins chargés (machincast.plugins.active),
que tests/conftest.py remet à vide après chaque scénario. Les fichiers de sons purs et la frise sont ceux de
tests/wave_tint_steps.py, que les plugins de teinte peuvent réutiliser.
"""

from collections.abc import Mapping, Sequence
from typing import Any

from PySide6.QtGui import QColor
from pytest_bdd import given, parsers, scenarios, then

from machincast import plugins
from machincast.interface.wave_tint import POINT, WaveTint
from tests.timeline_drawing import drawn_image
from tests.wave_tint_steps import HEIGHT, Trial, timeline_of

scenarios("wave_tint.feature")

BANDS = ((0.0, 250.0), (250.0, 4000.0), (4000.0, 20000.0))
"""Les bandes que demande le plugin imité : graves, médiums, aigus."""


def _primaries(levels: Sequence[float], base: QColor) -> QColor:
	"""La couleur du plugin imité : ses niveaux, rapportés au plus fort, en rouge, vert et bleu."""
	peak = max(levels)
	if peak <= 0:
		return base
	return QColor.fromRgbF(levels[0] / peak, levels[1] / peak, levels[2] / peak)


@given("un plugin qui teinte la forme d'onde d'après les bandes de 0 à 250 Hz, de 250 Hz à 4 kHz et de 4 à 20 kHz")
def tinting_plugin() -> None:
	def answer(_data: Mapping[str, Any]) -> WaveTint:
		return WaveTint(BANDS, _primaries)

	plugins.active().points.subscribe("teinte", POINT, answer)


@given(parsers.parse("un plugin qui répond « {text} » au point des teintes de la forme d'onde"))
def wrong_plugin(text: str) -> None:
	def answer(_data: Mapping[str, Any]) -> str:
		return text

	plugins.active().points.subscribe("teinte", POINT, answer)


@then("la forme d'onde a le niveau de chaque bande de chaque mesure")
def every_band(trial: Trial) -> None:
	shape = trial.shape
	assert shape is not None
	assert shape.bands
	# Le spectre perd, au bout du fichier, un ou deux intervalles que le niveau mesure : le rééchantillonnage et le
	# dernier tampon, trop court pour une FFT.
	assert 0 <= len(shape.peaks) - len(shape.bands) <= 2, (len(shape.bands), len(shape.peaks))
	for levels in shape.bands:
		assert len(levels) == len(BANDS), levels


@then(parsers.parse("la bande la plus forte de la forme d'onde est la bande {rank:d}"))
def strongest_band(trial: Trial, rank: int) -> None:
	shape = trial.shape
	assert shape is not None
	totals = [0.0] * len(BANDS)
	for levels in shape.bands:
		for index, level in enumerate(levels):
			totals[index] += level
	strongest = max(range(len(totals)), key=totals.__getitem__)
	assert strongest + 1 == rank, totals
	others = sorted(totals)[:-1]
	assert totals[strongest] > 3 * max(others), totals


@then("la forme d'onde n'a mesuré aucune bande")
def no_band(trial: Trial) -> None:
	shape = trial.shape
	assert shape is not None
	assert shape.tint is None
	assert shape.bands == []


@then(parsers.parse("dessinée sur une frise de {width:d} points, la forme d'onde reste grise"))
def grey(trial: Trial, width: int) -> None:
	image = drawn_image(timeline_of(trial, width, 1.0))
	colour = image.pixelColor(width // 6, HEIGHT // 2)
	spread = max(colour.red(), colour.green(), colour.blue()) - min(colour.red(), colour.green(), colour.blue())
	assert spread <= 3, colour
