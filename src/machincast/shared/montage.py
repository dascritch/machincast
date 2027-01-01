"""Le montage d'une simulation : ce que l'antenne aurait fait entendre, sonore par sonore
(https://github.com/dascritch/machincast/issues/107).

Machin player l'écrit, en JSON, avec les autres sorties d'une simulation : pour chaque voie, son fichier, son instant, la
partie jouée, son gain, ses effets et son enveloppe de volume, fondus compris. L'export en son le lit
(machincast.player.mixdown) : il fait donc entendre exactement les passages que la simulation a montrés, sans rejouer le
hasard ni relire la base.

Un stream n'est pas capté : il est au montage, sans fichier, pour que sa durée, silencieuse à l'export, puisse se dire.
"""

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta


@dataclass(frozen=True)
class Segment:
	"""Ce qu'une voie fait entendre."""

	start: float
	"""Son début, en secondes depuis celui du montage."""
	duration: float
	path: str | None
	"""Son fichier ; None pour un stream ou une entrée audio, que l'export laisse silencieux."""
	offset: float | None
	"""Où la lecture commence dans le fichier, en secondes ; None : au début du fichier."""
	volumes: tuple[tuple[float, float], ...]
	"""Son enveloppe : des instants depuis son début, en secondes, et leur volume, reliés par des droites."""
	gain: float = 0.0
	"""En dB, avant ses effets et son enveloppe."""
	effects: str | None = None
	"""Une description d'éléments GStreamer."""


@dataclass(frozen=True)
class Montage:
	start: datetime
	end: datetime
	segments: tuple[Segment, ...]

	@property
	def duration(self) -> timedelta:
		return self.end - self.start

	def missing(self) -> timedelta:
		"""La durée des streams et des entrées audio, silencieux à l'export."""
		seconds = 0.0
		for segment in self.segments:
			if segment.path is None:
				seconds += segment.duration
		return timedelta(seconds=seconds)

	def written(self) -> str:
		segments = [asdict(segment) for segment in self.segments]
		content = {"start": self.start.isoformat(), "end": self.end.isoformat(), "segments": segments}
		return json.dumps(content, ensure_ascii=False, indent="\t") + "\n"


def read(text: str) -> Montage:
	"""Le montage qu'une simulation a écrit."""
	content = json.loads(text)
	segments = []
	for segment in content["segments"]:
		volumes = tuple((instant, volume) for instant, volume in segment["volumes"])
		segments.append(Segment(**{**segment, "volumes": volumes}))
	start, end = datetime.fromisoformat(content["start"]), datetime.fromisoformat(content["end"])
	return Montage(start, end, tuple(segments))
