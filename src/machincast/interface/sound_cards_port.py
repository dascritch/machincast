"""Port des cartes son du poste (https://github.com/dascritch/machincast/issues/1015).

Il donne les cartes et les entrées que le poste voit, et joue le son de test sur l'une d'elles. L'écran relève ce son à
son rythme et le ferme ; il décide seul de ce qu'il en dit et du temps qu'il lui laisse (machincast.interface.sound_cards).
"""

from typing import Protocol

from machincast.configuration import AudioOutput
from machincast.devices import Device

TEST_SOUND_DURATION = 2.0
"""Secondes du son de test."""


class PlayedSound(Protocol):
	"""Le son de test, en train de se jouer."""

	def read(self) -> bool:
		"""Vrai quand il a été joué jusqu'au bout, sans attendre ; lève Unavailable si la carte ne le joue pas."""
		...

	def close(self) -> None:
		"""Demande son arrêt, sans l'attendre."""
		...


class SoundCardsPort(Protocol):
	"""output : le type de sortie, dont chacun a ses cartes."""

	def outputs(self, output: AudioOutput) -> list[Device]:
		"""Les cartes de sortie que voit la session."""
		...

	def on_air_outputs(self, output: AudioOutput) -> list[Device]:
		"""Les cartes où l'antenne peut jouer : le service de diffusion peut en avoir que la session ne voit pas."""
		...

	def inputs(self, output: AudioOutput) -> list[Device]:
		"""Les entrées de carte son du poste, celles du service comprises."""
		...

	def play_test(self, output: AudioOutput, device: str, *, on_air: bool) -> PlayedSound:
		"""Lance le son de test sur cette carte, sans attendre qu'il joue ; on_air : une carte de l'antenne, que le service
		peut occuper. Lève Unavailable s'il est impossible."""
		...
