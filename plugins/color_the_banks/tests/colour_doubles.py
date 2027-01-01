"""Doublure en mémoire du port des couleurs des banques (machincast_color_the_banks.banks_repository)."""

from collections.abc import Iterator
from contextlib import contextmanager

from machincast_color_the_banks.banks_repository import ColoursRepository

from machincast.plugins.repository import Unreachable


class InMemoryColours:
	def __init__(self) -> None:
		self.names: dict[int, str] = {}
		"""Le nom interne de chaque banque."""
		self.reachable = True
		self._colours: dict[int, str] = {}
		self._on_timeline = False

	def add_bank(self, name: str) -> int:
		bank = len(self.names) + 1
		self.names[bank] = name
		return bank

	def delete_bank(self, bank: int) -> None:
		del self.names[bank]

	def colours(self) -> dict[str, str]:
		return {self.names[bank]: colour for bank, colour in self._colours.items() if bank in self.names}

	def colour(self, bank: int) -> str | None:
		return self._colours.get(bank)

	def write_colour(self, bank: int, colour: str | None) -> None:
		self._colours.pop(bank, None)
		if colour is not None:
			self._colours[bank] = colour

	def on_timeline(self) -> bool:
		return self._on_timeline

	def colour_timeline(self, *, on: bool) -> None:
		self._on_timeline = on

	@contextmanager
	def opened(self) -> Iterator[ColoursRepository]:
		"""Le dépôt, comme l'ouvre le cœur (machincast.plugins.repository)."""
		if not self.reachable:
			raise Unreachable("connexion refusée")
		yield self
