"""Le port de la fiche d'une séquence (https://github.com/dascritch/machincast/issues/1159,
machincast.interface.sequence_card). L'adaptateur est machincast.interface.sequences_postgres, la doublure des tests
tests.doubles.sequences. La liste de ses éléments a les siens, machincast.interface.items_repository et
machincast.interface.elements_repository."""

from dataclasses import dataclass
from typing import Protocol

from machincast.interface.insertions_repository import Named
from machincast.shared.sequence_rules import SequenceNames


@dataclass(frozen=True)
class StoredSequence:
	name: str
	public_name: str | None
	hides: bool | None
	"""L'artiste et le titre masqués, ou affichés ; None, selon la banque ou le sonore."""


class SequencesRepository(SequenceNames, Protocol):
	"""name_taken vient de SequenceNames, dont se sert la règle du nom. Chaque opération lève Unreachable
	(machincast.plugins.repository) quand la base ne répond pas."""

	def sequence(self, identifier: int) -> StoredSequence | None: ...

	def events_calling(self, identifier: int) -> list[Named]:
		"""Les événements, non supprimés, dont la liste appelle la séquence, par nom."""
		...

	def insert(self, sequence: StoredSequence) -> int:
		"""L'identifiant de la nouvelle séquence."""
		...

	def update(self, identifier: int, sequence: StoredSequence) -> None: ...
