"""Port du décodage d'une forme d'onde (https://github.com/dascritch/machincast/issues/1015).

L'écran ouvre le décodage d'un fichier, sans rien jouer, prend une à une les mesures arrivées et le ferme. Il décide seul
du pas des mesures, de leur cache et du temps qu'une relève prend au plus (machincast.interface.timeline.WaveShape).
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

FrequencyBands = tuple[tuple[float, float], ...]
"""Des bandes de fréquences, en hertz : borne basse comprise, borne haute exclue."""


class DecodingFailure(Exception):
	"""Le fichier ne se décode pas : le message dit pourquoi."""


@dataclass(frozen=True)
class Level:
	"""Une mesure du niveau, du canal le plus fort : sa crête et son niveau moyen (RMS), de 0 à 1."""

	peak: float
	mean: float


@dataclass(frozen=True)
class Spectrum:
	"""Une mesure du spectre : le niveau de chaque bande demandée, de 0 vers le haut."""

	levels: tuple[float, ...]


@dataclass(frozen=True)
class Loaded:
	"""Le début du fichier est lu : sa durée en secondes, ou None s'il ne la donne pas. Les mesures attendent
	Decoding.measure."""

	duration: float | None


@dataclass(frozen=True)
class End:
	"""Tout le fichier est mesuré."""


Arrival = Level | Spectrum | Loaded | End


class Decoding(Protocol):
	"""Le décodage d'un fichier."""

	def read(self) -> Arrival | None:
		"""Ce qui est arrivé ensuite, sans attendre ; None s'il n'y a encore rien. Lève DecodingFailure si le fichier ne se
		décode pas."""
		...

	def measure(self, step: float) -> None:
		"""Mesure tout le fichier, une mesure toutes les `step` secondes de son."""
		...

	def close(self) -> None:
		"""Arrête le décodage, sans l'attendre."""
		...


class WavePort(Protocol):
	def open(self, path: Path, step: float | None, bands: FrequencyBands) -> Decoding:
		"""Lance le décodage du fichier, sans l'attendre, et ses mesures toutes les `step` secondes ; sans pas, lit d'abord sa
		durée (Loaded). Sans bandes, le spectre n'est pas mesuré."""
		...
