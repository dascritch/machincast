"""Doublure en mémoire du port des sonores d'une banque (machincast.interface.bank_sounds_repository), pour sa suite de
contrat et les scénarios de la fiche d'une banque (https://github.com/dascritch/machincast/issues/1159).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from collections import Counter

from machincast.interface.bank_sounds_repository import BankPage, BankSound
from machincast.plugins.repository import Unreachable


class InMemoryBankSounds:
	def __init__(self) -> None:
		self.sounds: dict[int, BankSound] = {}
		"""Les sonores en base, par identifiant."""
		self.banks: dict[int, dict[int, int]] = {}
		"""La position de chaque sonore, dans chaque banque."""
		self.error = ""
		"""Ce que répond une base injoignable ; vide, elle répond."""

	def page(self, bank: int, after: int, limit: int | None) -> BankPage:
		places = self.banks.get(bank, {})
		following = [sound for sound in self.locked(bank) if places[sound] > after]
		shown = following[:limit]
		left = following[len(shown) :]
		sounds = [self.sounds[sound] for sound in shown]
		if left == []:
			return BankPage(sounds)
		return BankPage(sounds, places[shown[-1]], dict(Counter(self.sounds[sound].state for sound in left)))

	def by_identifier(self, sounds: list[int]) -> list[BankSound]:
		self._reach()
		return [self.sounds[sound] for sound in sounds if sound in self.sounds]

	def by_file(self, files: list[str]) -> list[BankSound]:
		self._reach()
		return [sound for sound in self.sounds.values() if sound.file in files]

	def locked(self, bank: int) -> list[int]:
		self._reach()
		places = self.banks.get(bank, {})
		return sorted(places, key=lambda sound: places[sound])

	def existing(self, sounds: list[int]) -> set[int]:
		self._reach()
		return set(sounds) & set(self.sounds)

	def keep(self, bank: int, sounds: list[int]) -> None:
		self._reach()
		places = self.banks.get(bank, {})
		self.banks[bank] = {sound: place for sound, place in places.items() if sound in sounds}

	def place(self, bank: int, sounds: list[int], after: int) -> None:
		self._reach()
		placed = {sound: place for place, sound in enumerate(sounds, start=after + 1)}
		self.banks[bank] = {**self.banks.get(bank, {}), **placed}

	def _reach(self) -> None:
		if self.error != "":
			raise Unreachable(self.error)
