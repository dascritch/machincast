"""Port des extraits d'un sonore : le son lui-même, là où les formes d'onde n'en mesurent que le niveau
(https://github.com/dascritch/machincast/issues/1006). L'adaptateur est machincast.interface.excerpt_gstreamer, la doublure
des tests tests.doubles.excerpts."""

from pathlib import Path
from typing import Protocol

from machincast.interface.transition_rules import Excerpt


class ExcerptPort(Protocol):
	def decode(self, path: Path, start: float, duration: float) -> Excerpt:
		"""Cette partie du fichier, en secondes, à transition_rules.RATE échantillons par seconde, silencieuse là où le
		fichier n'a rien. Attend la fin du décodage : à appeler hors du fil de l'interface. Lève DecodingFailure
		(machincast.interface.wave_port) si le fichier ne se décode pas."""
		...
