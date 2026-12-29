"""Le port des vérifications demandées depuis l'interface (https://github.com/dascritch/machincast/issues/1159, machincast.interface.check). L'adaptateur est
machincast.interface.sound_checks_postgres, la doublure des tests tests.doubles.sound_checks."""

import threading
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol


class ImpossibleCheck(Exception):
	"""La vérification n'a pas pu se faire, pour cette raison : un format que rien ne sait décoder, une base qui ne
	répond pas, ou un sonore qui n'y est plus."""


@dataclass(frozen=True)
class CheckedSound:
	"""Un sonore, à l'état que lui laisse sa vérification."""

	artist: str | None
	title: str | None
	location: str | None
	state: str


@dataclass(frozen=True)
class Audited:
	sound: CheckedSound
	already: bool
	"""Déjà audité au même seuil, son fichier inchangé depuis : il n'a pas été relu
	(https://github.com/dascritch/machincast/issues/206)."""


class SoundChecks(Protocol):
	"""Chaque opération bloque son appelant, qui l'appelle dans un fil à lui. Une fois stop posé, elle rend la main, l'examen
	en cours abandonné et son sonore laissé tel quel (https://github.com/dascritch/machincast/issues/1013). Elle lève
	ImpossibleCheck."""

	def check(self, sounds: Sequence[int], silence_threshold: float, stop: threading.Event) -> list[CheckedSound]:
		"""Vérifie ces sonores, et les rend par identifiant. Ceux dont l'audit est demandé en base le sont en entier, leurs
		silences mesurés à ce seuil, en dB."""
		...

	def audit(self, sound: int, silence_threshold: float, stop: threading.Event) -> Audited:
		"""L'audit complet d'un sonore, sauf s'il est déjà audité."""
		...

	def audit_again(self, sound: int, silence_threshold: float, stop: threading.Event) -> Audited:
		"""L'audit complet d'un sonore, même déjà audité (https://github.com/dascritch/machincast/issues/388)."""
		...
