"""Doublure en mémoire du port des extraits d'un sonore (https://github.com/dascritch/machincast/issues/1006)."""

from pathlib import Path

import numpy

from machincast.interface.transition_rules import RATE, Excerpt
from machincast.interface.wave_port import DecodingFailure

SILENCE = 0.5
"""Secondes silencieuses au début et à la fin de chaque fichier, comme « silences.flac »."""
FILE = 2.0
"""La durée des fichiers dont le scénario ne dit rien."""


class InMemoryExcerpts:
	"""Un fichier donne une onde carrée, entre ses deux silences ; absent du disque, il ne se décode pas."""

	def __init__(self) -> None:
		self.durations: dict[Path, float] = {}
		"""Celle de chaque fichier, que le scénario règle."""
		self.decoded: list[tuple[Path, float, float]] = []

	def decode(self, path: Path, start: float, duration: float) -> Excerpt:
		if not path.is_file():
			raise DecodingFailure(f"{path} n'existe pas")
		self.decoded.append((path, start, duration))
		instants = start + numpy.arange(round(duration * RATE)) / RATE
		heard = (instants >= SILENCE) & (instants < self.durations.get(path, FILE) - SILENCE)
		wave = 0.5 * numpy.sign(numpy.sin(2 * numpy.pi * 100 * instants) + 0.001) * heard
		return Excerpt(numpy.column_stack((wave, wave)).astype(numpy.float32), start)
