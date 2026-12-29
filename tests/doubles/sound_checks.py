"""Doublure en mémoire du port des vérifications (machincast.interface.sound_checks_repository), pour sa suite de contrat et
les scénarios des deux vérifications (https://github.com/dascritch/machincast/issues/1159).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

import threading
from collections.abc import Sequence
from dataclasses import replace

from machincast.interface.sound_checks_repository import Audited, CheckedSound, ImpossibleCheck


class InMemorySoundChecks:
	def __init__(self) -> None:
		self.sounds: dict[int, CheckedSound] = {}
		self.found: dict[int, str] = {}
		"""L'état que le fichier de chaque sonore lui vaut, une fois relu."""
		self.audited: dict[int, float] = {}
		"""Le seuil du dernier audit de chaque sonore."""
		self.error = ""
		"""Pourquoi aucune vérification n'est possible ; vide, elles le sont."""
		self.read: list[int] = []
		"""Les sonores relus, dans l'ordre."""
		self.started = threading.Event()
		self.resumption = threading.Event()
		"""Une vérification attend qu'il soit posé ; il l'est, sauf dans un scénario qui la retient."""
		self.resumption.set()

	def check(self, sounds: Sequence[int], _silence_threshold: float, stop: threading.Event) -> list[CheckedSound]:
		self._begin(stop)
		known = [sound for sound in sorted(sounds) if sound in self.sounds]
		for sound in known:
			self._read(sound, stop)
		return [self.sounds[sound] for sound in known]

	def audit(self, sound: int, silence_threshold: float, stop: threading.Event) -> Audited:
		if self.audited.get(sound) == silence_threshold:
			self._begin(stop)
			return Audited(self.sounds[sound], already=True)
		return self.audit_again(sound, silence_threshold, stop)

	def audit_again(self, sound: int, silence_threshold: float, stop: threading.Event) -> Audited:
		self._begin(stop)
		if sound not in self.sounds:
			raise ImpossibleCheck("le sonore n'est plus en base")
		self._read(sound, stop)
		if not stop.is_set():
			self.audited[sound] = silence_threshold
		return Audited(self.sounds[sound], already=False)

	def _begin(self, stop: threading.Event) -> None:
		self.started.set()
		while (not stop.is_set()) and (not self.resumption.wait(0.01)):
			pass
		if self.error != "":
			raise ImpossibleCheck(self.error)

	def _read(self, sound: int, stop: threading.Event) -> None:
		if stop.is_set():
			return
		self.read.append(sound)
		self.sounds[sound] = replace(self.sounds[sound], state=self.found[sound])
