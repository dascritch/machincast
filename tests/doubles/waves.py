"""Doublure en mémoire du port du décodage d'une forme d'onde (machincast.interface.wave_port), sans GStreamer
(https://github.com/dascritch/machincast/issues/1015)."""

from collections.abc import Iterator
from pathlib import Path

from machincast.interface.wave_port import (
	Arrival,
	DecodingFailure,
	End,
	FrequencyBands,
	Level,
	Loaded,
	Spectrum,
)

LEVEL = Level(peak=0.5, mean=0.25)


class InMemoryDecoding:
	"""Le décodage d'un son égal, déjà fini : tout ce qu'il donne attend d'être lu."""

	def __init__(self, waves: "InMemoryWaves", step: float | None, bands: FrequencyBands) -> None:
		self.waves = waves
		self.bands = bands
		self.step = step
		self.closed = False
		self._arrivals: Iterator[Arrival] = iter(())
		if step is None:
			self._arrivals = iter((Loaded(waves.duration),))
		else:
			self.measure(step)

	def measure(self, step: float) -> None:
		self.step = step
		self._arrivals = self._measures(step)

	def _measures(self, step: float) -> Iterator[Arrival]:
		done = 0
		length = (self.waves.duration) or (1.0)
		while (self.waves.endless) or (done < round(length / step)):
			yield LEVEL
			if self.bands != ():
				yield Spectrum((0.5,) * len(self.bands))
			done += 1
		yield End()

	def read(self) -> Arrival | None:
		if self.waves.problem is not None:
			raise DecodingFailure(self.waves.problem)
		return next(self._arrivals, None)

	def close(self) -> None:
		self.closed = True


class InMemoryWaves:
	"""Adaptateur en mémoire pour WavePort : tout fichier y donne le même son."""

	def __init__(self, duration: float | None = 2.0, problem: str | None = None, *, endless: bool = False) -> None:
		"""duration : ce que le fichier dit de sa durée ; endless : ses mesures n'ont pas de fin."""
		self.duration = duration
		self.problem = problem
		self.endless = endless
		self.opened: list[InMemoryDecoding] = []

	def open(self, path: Path, step: float | None, bands: FrequencyBands) -> InMemoryDecoding:
		decoding = InMemoryDecoding(self, step, bands)
		self.opened.append(decoding)
		return decoding
