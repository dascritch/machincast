"""La teinte de la forme d'onde, qu'un plugin peut donner (https://github.com/dascritch/machincast/issues/807).

Le point du cœur « interface.wave_tint » est demandé, sans donnée, à la construction de chaque forme d'onde
(machincast.interface.timeline.WaveShape). Le plugin répond une WaveTint :

- ses bandes de fréquences, en hertz, de la plus basse à la plus haute, chacune de sa borne basse comprise à sa borne
  haute exclue ;
- la couleur qu'il donne à une colonne de la frise, d'après le niveau de chaque bande (de 0 vers le haut, dans l'ordre
  des bandes) et la couleur du dessin sans plugin, celle du texte : elle prend les opacités des deux courbes de la
  forme d'onde, ses crêtes et son niveau moyen.

Sans réponse valide, la forme d'onde ne mesure aucune bande, et se dessine en gris. La première réponse valide l'emporte.
La forme d'onde mesure les bandes par FFT : machincast.interface.timeline.WaveShape.
"""

import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from PySide6.QtGui import QColor

from machincast import plugins
from machincast.i18n import _

log = logging.getLogger(__name__)

POINT = "interface.wave_tint"
"""Le point d'extension de la teinte de la forme d'onde (machincast.plugins.points.CORE)."""


@dataclass(frozen=True)
class WaveTint:
	"""Ce qu'un plugin répond au point « interface.wave_tint » : les bandes à mesurer, et la couleur d'une colonne."""

	bands: tuple[tuple[float, float], ...]
	"""Les bandes de fréquences, en hertz : de la borne basse comprise à la borne haute exclue."""
	colour: Callable[[Sequence[float], QColor], QColor]
	"""La couleur d'une colonne : le niveau de chaque bande, et la couleur du texte, celle du dessin sans plugin."""

	def valid(self) -> bool:
		"""Au moins une bande, chacune d'une borne basse positive sous sa borne haute."""
		if not self.bands:
			return False
		for low, high in self.bands:
			if not (0 <= low < high):
				return False
		return True


def asked() -> WaveTint | None:
	"""La teinte que donne un plugin à la forme d'onde ; None sans plugin qui réponde."""
	for plugin, answer in plugins.active().points.collect(POINT):
		if (isinstance(answer, WaveTint)) and (answer.valid()):
			return answer
		log.warning(_("plugin “{plugin}”: a valid tint of the waveform is expected").format(plugin=plugin))
	return None
