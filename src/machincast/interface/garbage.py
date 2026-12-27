"""Le ramasse-miettes de Python, dans le seul fil de l'interface (https://github.com/dascritch/machincast/issues/1140).

Python ramasse les objets qui ne servent plus dans le fil qui en crée le plus à ce moment-là : celui qui lit le niveau de
la carte de l'antenne, une recherche, un plugin. Un écran fermé était alors détruit hors du fil de Qt, avec ses
minuteurs : la mémoire du programme s'abîmait, et il s'arrêtait plus tard, n'importe où.

Le ramassage automatique est donc coupé, et un minuteur de Qt ramasse toutes les PERIOD millisecondes. Ce qui existe
déjà au lancement (modules, textes) dure autant que le programme : gelé, il n'est plus parcouru.
"""

import gc

from PySide6.QtCore import QObject, QTimer

PERIOD = 10_000
"""Millisecondes entre deux ramassages, d'une dizaine de millisecondes chacun."""


def collect_here(parent: QObject) -> QTimer:
	"""Ne ramasse plus que dans le fil de parent, tant qu'il existe."""
	gc.disable()
	gc.freeze()
	timer = QTimer(parent)
	timer.setInterval(PERIOD)
	timer.timeout.connect(gc.collect)
	timer.start()
	return timer
