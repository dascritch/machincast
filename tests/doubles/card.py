"""Doublure en mémoire du port commun aux fiches (machincast.interface.card_repository), pour sa suite de contrat et les
scénarios d'une fiche (https://github.com/dascritch/machincast/issues/1159).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from collections.abc import Iterator
from contextlib import contextmanager

from machincast.plugins.repository import Unreachable


class InMemoryCard:
	def __init__(self) -> None:
		self.names: dict[int, str] = {}
		"""Les éléments de ce genre, par identifiant, avec leur nom interne."""
		self.deleted: set[int] = set()
		self.sounds: dict[str, int] = {}
		"""Le sonore de chaque fichier en base."""
		self.error = ""
		"""Ce que répond une base injoignable ; vide, elle répond."""

	def exists(self, identifier: int) -> bool:
		self._reach()
		return identifier in self.names

	def name_taken(self, name: str) -> bool:
		self._reach()
		return any((known == name) and (identifier not in self.deleted) for identifier, known in self.names.items())

	def row(self, identifier: int) -> dict[str, object]:
		self._reach()
		return {"id": identifier, "internal_name": self.names[identifier]}

	def sounds_of_files(self, files: list[str]) -> dict[str, int]:
		self._reach()
		return {file: self.sounds[file] for file in files if file in self.sounds}

	def add_sounds(self, files: list[str]) -> dict[str, int]:
		self._reach()
		added = {file: len(self.sounds) + rank for rank, file in enumerate(files, start=1)}
		self.sounds |= added
		return added

	@contextmanager
	def together(self) -> Iterator[None]:
		self._reach()
		names, sounds = dict(self.names), dict(self.sounds)
		try:
			yield
		except BaseException:
			self.names, self.sounds = names, sounds
			raise

	def _reach(self) -> None:
		if self.error != "":
			raise Unreachable(self.error)
