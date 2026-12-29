"""Le port de l'état des sonores (https://github.com/dascritch/machincast/issues/1159,
machincast.interface.sound_card). L'adaptateur est machincast.interface.sound_states_postgres, la doublure des tests
tests.doubles.sound_states."""

from typing import Protocol


class SoundStatesRepository(Protocol):
	"""Chaque opération lève Unreachable (machincast.plugins.repository) quand la base ne répond pas."""

	def ask_recheck(self, sounds: list[int]) -> list[int]:
		"""Parmi ces sonores, à appeler avant de les activer, les fichiers désactivés ou expirés : l'indexeur n'a pas
		changé leur état pendant ce temps, même devenus défectueux. Leur vérification complète est demandée
		(https://github.com/dascritch/machincast/issues/1018)."""
		...
