"""Doublure en mémoire du port des cartes son (machincast.interface.sound_cards_port), sans GStreamer
(https://github.com/dascritch/machincast/issues/1015)."""

from collections.abc import Sequence

from machincast.configuration import AudioOutput
from machincast.devices import Device
from machincast.unavailable import Unavailable


class InMemoryPlayedSound:
	"""Un son de test qui se joue jusqu'à ce que le test le finisse, ou le fasse échouer."""

	def __init__(self, *, played: bool) -> None:
		self.played = played
		self.problem: str | None = None
		self.closed = False

	def read(self) -> bool:
		if self.problem is not None:
			raise Unavailable(self.problem)
		return self.played

	def close(self) -> None:
		self.closed = True


class InMemorySoundCards:
	"""Adaptateur en mémoire pour SoundCardsPort : les mêmes cartes pour chaque type de sortie."""

	def __init__(
		self, cards: Sequence[Device] = (), audio_inputs: Sequence[Device] = (), *, instant: bool = False
	) -> None:
		"""instant : un son de test est aussitôt joué jusqu'au bout."""
		self.instant = instant
		self.cards = list(cards)
		self.audio_inputs = list(audio_inputs)
		self.refused: str | None = None
		"""Pourquoi aucun son de test ne se lance."""
		self.requests: list[tuple[AudioOutput, str, bool]] = []
		"""Les sons de test demandés : la sortie, la carte, et si c'est celle de l'antenne."""
		self.sounds: list[InMemoryPlayedSound] = []

	def outputs(self, output: AudioOutput) -> list[Device]:
		return list(self.cards)

	def on_air_outputs(self, output: AudioOutput) -> list[Device]:
		return list(self.cards)

	def inputs(self, output: AudioOutput) -> list[Device]:
		return list(self.audio_inputs)

	def play_test(self, output: AudioOutput, device: str, *, on_air: bool) -> InMemoryPlayedSound:
		if self.refused is not None:
			raise Unavailable(self.refused)
		self.requests.append((output, device, on_air))
		sound = InMemoryPlayedSound(played=self.instant)
		self.sounds.append(sound)
		return sound
