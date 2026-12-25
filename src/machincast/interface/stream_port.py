"""Port du test d'un flux (https://github.com/dascritch/machincast/issues/1015).

L'écran ouvre l'écoute d'une adresse, sans rien jouer, la relève à son rythme et la ferme. Il décide seul de ce qui prouve
que le flux répond, et du temps qu'il lui laisse (machincast.interface.stream_trial).
"""

from dataclasses import dataclass
from datetime import timedelta
from typing import Protocol


class StreamFailure(Exception):
	"""Le flux ne s'écoute pas : le message, une phrase entière, dit pourquoi."""


@dataclass(frozen=True)
class Heard:
	"""Ce qu'un flux a donné depuis son ouverture."""

	sound: timedelta = timedelta()
	"""La durée du son décodé."""
	stream_type: str | None = None
	bitrate: int | None = None
	"""En bits par seconde : le débit nominal du flux, sinon le premier mesuré."""


class StreamListening(Protocol):
	"""L'écoute ouverte d'un flux."""

	def read(self) -> Heard:
		"""Ce que le flux a donné, sans attendre ; lève StreamFailure s'il s'est arrêté sur une erreur."""
		...

	def close(self) -> None:
		"""Demande la fermeture de la connexion, sans l'attendre."""
		...


class StreamPort(Protocol):
	def open(self, address: str) -> StreamListening:
		"""Écoute cette adresse, sans attendre sa réponse ; lève StreamFailure si ce n'est pas une adresse."""
		...
