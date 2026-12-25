"""Port des niveaux de l'antenne et des entrées audio (https://github.com/dascritch/machincast/issues/1015).

L'écran ouvre une écoute, la relève à son rythme et la ferme. Il décide seul de ce que valent les relevés : blanc,
saturation, port gelé ou ralenti (machincast.interface.monitor).
"""

from typing import Protocol

from machincast.configuration import Audio
from machincast.interface.level_reading import Reading

INTERVAL = 0.05
"""Secondes entre deux relevés d'une écoute."""


class Listening(Protocol):
	"""Une écoute ouverte : ses niveaux, sans rien jouer."""

	def read(self) -> list[Reading]:
		"""Les relevés arrivés depuis le dernier appel, sans attendre. Lève Unavailable si l'écoute n'a pas pu s'ouvrir, ou
		s'est fermée."""
		...

	def close(self) -> None:
		"""Demande la fermeture, sans l'attendre."""
		...

	def released(self, delay: float) -> bool:
		"""L'écoute fermée a libéré son périphérique, ou le fait dans les `delay` secondes. Un serveur audio qui ne répond
		plus le retient (https://github.com/dascritch/machincast/issues/346)."""
		...


class LevelPort(Protocol):
	"""Ouvre une écoute, sans attendre qu'elle donne du son ; lève Unavailable si elle est impossible."""

	def on_air(self, audio: Audio) -> Listening:
		"""Le port de monitoring de l'antenne."""
		...

	def input(self, audio: Audio, device: str) -> Listening:
		"""Une entrée audio, par la sortie de ces réglages."""
		...
