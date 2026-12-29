"""Doublure en mémoire du port de la fiche d'une séquence (machincast.interface.sequences_repository), pour sa suite de
contrat et les scénarios de la fiche (https://github.com/dascritch/machincast/issues/1159).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from machincast.interface.insertions_repository import Named
from machincast.interface.sequences_repository import StoredSequence
from machincast.plugins.repository import Unreachable


class InMemorySequences:
	def __init__(self) -> None:
		self.sequences: dict[int, StoredSequence] = {}
		self.deleted: set[int] = set()
		self.calling: dict[int, list[Named]] = {}
		"""Les événements qui appellent chaque séquence."""
		self.error = ""
		"""Ce que répond une base injoignable ; vide, elle répond."""

	def sequence(self, identifier: int) -> StoredSequence | None:
		self._reach()
		return self.sequences.get(identifier)

	def events_calling(self, identifier: int) -> list[Named]:
		self._reach()
		return sorted(self.calling.get(identifier, []), key=lambda event: (event.name, event.identifier))

	def insert(self, sequence: StoredSequence) -> int:
		self._reach()
		identifier = max(self.sequences, default=0) + 1
		self.sequences[identifier] = sequence
		return identifier

	def update(self, identifier: int, sequence: StoredSequence) -> None:
		self._reach()
		self.sequences[identifier] = sequence

	def name_taken(self, name: str, identifier: int | None) -> bool:
		self._reach()
		others = [known for number, known in self.sequences.items() if number not in {identifier, *self.deleted}]
		return any(known.name == name for known in others)

	def _reach(self) -> None:
		if self.error != "":
			raise Unreachable(self.error)
