"""La couleur d'une colonne de la forme d'onde d'après ses fréquences (https://github.com/dascritch/machincast/issues/807).

Les niveaux de trois bandes, graves jusqu'à 250 Hz, médiums jusqu'à 4 kHz, aigus jusqu'à 20 kHz, sont le rouge, le
vert et le bleu d'une couleur, rapportés au plus fort des trois :

- la teinte est celle de cette couleur : les graves seuls en rouge, les médiums seuls en vert, les aigus seuls en bleu,
  graves et médiums à parts égales en jaune ;
- la saturation est ce que le plus faible des trois laisse au plus fort : trois niveaux égaux, ou aucun, n'ont pas de
  teinte ; la colonne garde alors la couleur du texte, le gris de la forme d'onde sans plugin ;
- la luminosité n'est pas touchée : la colonne est de la couleur pleine de cette teinte, mêlée à celle du texte selon la
  saturation, et la forme d'onde la dessine avec les opacités de ses deux courbes, crêtes et niveau moyen.
"""

from collections.abc import Sequence

from PySide6.QtGui import QColor

from machincast.interface.wave_tint import WaveTint

BANDS = ((0.0, 250.0), (250.0, 4000.0), (4000.0, 20000.0))
"""Les bandes de fréquences, en hertz : graves, médiums, aigus ; de la borne basse comprise à la borne haute exclue."""


def colour(levels: Sequence[float], text: QColor) -> QColor:
	"""La couleur d'une colonne : ses niveaux, graves, médiums et aigus ; text, la couleur du texte."""
	strongest = max(levels)
	if strongest <= 0:
		return text
	mix = QColor.fromRgbF(levels[0] / strongest, levels[1] / strongest, levels[2] / strongest)
	saturation = mix.hsvSaturationF()
	if saturation <= 0:
		return text
	full = QColor.fromHsvF(mix.hsvHueF(), 1.0, 1.0)
	return QColor.fromRgbF(
		text.redF() * (1 - saturation) + full.redF() * saturation,
		text.greenF() * (1 - saturation) + full.greenF() * saturation,
		text.blueF() * (1 - saturation) + full.blueF() * saturation,
	)


def tint() -> WaveTint:
	"""Ce que le plugin répond au point « interface.wave_tint »."""
	return WaveTint(BANDS, colour)
