"""Doublure en mémoire du port des niveaux (machincast.interface.level_port), pour tester les écrans et les règles du
moniteur sans GStreamer (https://github.com/dascritch/machincast/issues/1015)."""

from __future__ import annotations

from collections.abc import Sequence

from machincast.configuration import Audio
from machincast.interface.level_reading import Reading
from machincast.unavailable import INPUT_NOT_FOUND, Unavailable, check

SOUND = Reading([-20.0, -20.0], [-17.0, -17.0])
"""Un son ordinaire, en stéréo : ni blanc, ni saturation."""


class InMemoryListening:
	"""Une écoute qui donne à chaque relève les relevés que le test y met."""

	def __init__(self, *, releasing: bool) -> None:
		self.arriving = [SOUND]
		"""Ce que rend chaque relève."""
		self.problem: str | None = None
		"""Pourquoi l'écoute s'est fermée d'elle-même."""
		self.closed = False
		self.releasing = releasing

	def read(self) -> list[Reading]:
		if self.problem is not None:
			raise Unavailable(self.problem)
		return list(self.arriving)

	def close(self) -> None:
		self.closed = True

	def released(self, delay: float) -> bool:
		return (self.closed) and (self.releasing)


class InMemoryLevels:
	"""Adaptateur en mémoire pour LevelPort : il garde les écoutes ouvertes, dans l'ordre."""

	def __init__(self, inputs: Sequence[str] | None = None) -> None:
		"""inputs : les entrées que le poste voit ; None, toutes."""
		self.inputs = inputs
		self.opened: list[InMemoryListening] = []
		self.arriving = [SOUND]
		"""Ce que donnera à chaque relève la prochaine écoute ouverte."""
		self.problem: str | None = None
		"""Pourquoi la prochaine écoute ouverte se fermera d'elle-même."""
		self.refusal: str | None = None
		"""Pourquoi aucune écoute ne s'ouvre plus."""
		self.releasing = True
		"""Une écoute fermée libère son périphérique ; faux, comme un serveur audio qui ne répond plus."""

	def on_air(self, audio: Audio) -> InMemoryListening:
		check(audio)
		return self._open()

	def input(self, audio: Audio, device: str) -> InMemoryListening:
		if (self.inputs is not None) and (device not in self.inputs):
			raise Unavailable(INPUT_NOT_FOUND)
		return self._open()

	def _open(self) -> InMemoryListening:
		if self.refusal is not None:
			raise Unavailable(self.refusal)
		listening = InMemoryListening(releasing=self.releasing)
		listening.arriving, listening.problem = self.arriving, self.problem
		self.opened.append(listening)
		return listening
