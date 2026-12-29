"""Le port de l'état des sonores (https://github.com/dascritch/machincast/issues/1159), pour la fiche d'un sonore
(machincast.interface.sound_card), celle d'une banque (machincast.interface.bank_card) et les actions sur une sélection
(machincast.interface.groups). L'adaptateur est
machincast.interface.sound_states_postgres, la doublure des tests tests.doubles.sound_states."""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol


@dataclass(frozen=True)
class Enabled:
	"""Des sonores activés."""

	count: int
	"""Combien ne l'étaient pas déjà."""
	to_recheck: list[int]
	"""Les fichiers à revérifier, comme les rend SoundStatesRepository.ask_recheck."""


class SoundStatesRepository(Protocol):
	"""Un sonore en aperçu ou défectueux ne s'active pas : seul l'indexeur le rend jouable
	(https://github.com/dascritch/machincast/issues/1018). Chaque opération lève Unreachable
	(machincast.plugins.repository) quand la base ne répond pas."""

	def ask_recheck(self, sounds: list[int]) -> list[int]:
		"""Parmi ces sonores, à appeler avant de les activer, les fichiers désactivés ou expirés : l'indexeur n'a pas
		changé leur état pendant ce temps, même devenus défectueux. Leur vérification complète est demandée
		(https://github.com/dascritch/machincast/issues/1018)."""
		...

	def later_among(self, sounds: list[int], instant: datetime) -> list[int]:
		"""Parmi ces sonores à activer, ceux dont la diffusion ne commence qu'après cet instant, s'ils sont au milieu
		d'autres (https://github.com/dascritch/machincast/issues/962) ; aucun sinon."""
		...

	def enable(self, sounds: list[int], instant: datetime) -> Enabled:
		"""Active ces sonores ; une diffusion qui devait commencer plus tard commence à cet instant."""
		...

	def wait(self, sounds: list[int], instant: datetime) -> list[int]:
		"""Ces sonores à activer attendent leur date de début, programmés jusqu'à elle ; actifs si elle est venue. Rend
		les fichiers à revérifier, comme ask_recheck."""
		...

	def disable(self, sounds: list[int]) -> int:
		"""Désactive ces sonores, sauf ceux en aperçu ; le nombre de ceux qui changent."""
		...

	def faulty(self, sounds: list[int]) -> int:
		"""Combien de ces sonores l'indexeur a écartés."""
		...
