"""Port de la lecture en pré-écoute (https://github.com/dascritch/machincast/issues/1015).

L'écran ouvre une lecture sur la sortie de pré-écoute, la commande, prend une à une ses nouvelles et la ferme. Il décide
seul de ce qu'elles valent : lecteur bloqué, adresse de secours, écoute comme à l'antenne
(machincast.interface.preview_player.Player). Une lecture ne joue qu'un son.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from machincast.configuration import Audio, AudioOutput
from machincast.interface.transition_rules import Sound
from machincast.listening.level_reading import Reading
from machincast.shared.feed_access import Authentication


class PlaybackFailure(Exception):
	"""La lecture s'est arrêtée sur une erreur : le message dit laquelle. status : la réponse HTTP en erreur du serveur,
	« HTTP 404 Not Found » ; None sans elle."""

	def __init__(self, message: str, status: str | None = None) -> None:
		super().__init__(message)
		self.status = status


@dataclass(frozen=True)
class Destination:
	"""Où joue la pré-écoute : le type de sortie, et son périphérique."""

	output: AudioOutput
	device: str


@dataclass(frozen=True)
class Tags:
	"""Ce que le son dit de lui-même : son codec, et son débit en bits par seconde ; None pour ce qu'il ne dit pas."""

	codec: str | None
	bitrate: int | None


@dataclass(frozen=True)
class Format:
	"""L'échantillonnage du son, en hertz, et ses canaux."""

	frequency: int
	channels: int


@dataclass(frozen=True)
class End:
	"""Le son a été joué jusqu'au bout."""


News = Reading | Tags | Format | End


class Playback(Protocol):
	"""La lecture ouverte d'un son ; aucune commande n'attend le serveur audio, sauf seek, une seconde au plus."""

	def play(self) -> None:
		"""Lance la lecture, ou la reprend ; lève Unavailable si elle est impossible."""
		...

	def pause(self) -> None: ...

	def close(self) -> None: ...

	def seek(self, position: float) -> bool:
		"""Va à cette position, en secondes ; faux si la lecture n'a pas encore reçu de son : la demande est perdue."""
		...

	def set_volume(self, volume: float) -> None:
		"""De 0 à 1, pour un fichier ou un stream ; sans effet sur l'antenne et une entrée audio, à plein volume."""
		...

	def read(self) -> News | None:
		"""La nouvelle suivante, sans attendre ; None s'il n'y en a plus. Lève PlaybackFailure si la lecture a échoué."""
		...

	def started(self) -> bool:
		"""La lecture a reçu du son, en lecture comme en pause."""
		...

	def position(self) -> float | None: ...

	def duration(self) -> float | None: ...

	def filling(self) -> float | None:
		"""La part remplie de la mémoire tampon d'un stream, de 0 à 1 ; None sans elle."""
		...


class PlaybackPort(Protocol):
	"""Ouvre une lecture, sans la lancer ; lève Unavailable si elle est impossible."""

	def file(self, path: Path, destination: Destination) -> Playback: ...

	def stream(
		self, address: str, destination: Destination, *, buffer: float, authentication: Authentication | None
	) -> Playback:
		"""buffer : les secondes de sa mémoire tampon."""
		...

	def sound(self, sound: Sound, destination: Destination) -> Playback:
		"""Un son calculé, à transition_rules.RATE échantillons par seconde : il se joue depuis la mémoire, sans fichier, et
		sans déplacement (https://github.com/dascritch/machincast/issues/1006)."""
		...

	def on_air(self, audio: Audio, destination: Destination) -> Playback:
		"""L'antenne, sur son port de monitoring."""
		...

	def input(self, audio: Audio, device: str, destination: Destination) -> Playback:
		"""Une entrée audio, par la sortie de ces réglages."""
		...
