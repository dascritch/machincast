"""Les genres d'éléments que l'interface montre (https://github.com/dascritch/machincast/issues/898).

Une radio qui n'a aucune séquence, ou moins de deux événements ou de deux banques, n'a rien à y distinguer : ni colonne
dans les tableaux, ni ligne pour le sonore à l'antenne, ni entrée de menu qui s'appuie sur le genre. Le genre se montre
dès que la base le justifie ; une base illisible les montre tous.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from machincast.i18n import _
from machincast.interface.kinds_repository import Counts, KindsRepository
from machincast.interface.reading import read_or

EVENTS_FROM = 2
SEQUENCES_FROM = 1
BANKS_FROM = 2
"""Le nombre d'éléments à partir duquel leur genre se montre : une séquence, mais deux événements ou deux banques."""


@dataclass(frozen=True)
class Kinds:
	"""Ce que la base justifie de montrer."""

	event: bool = True
	sequence: bool = True
	bank: bool = True

	def missing(self, keys: Sequence[str]) -> set[int]:
		"""Les positions des colonnes, nommées par ces clés, d'un genre qui ne se montre pas."""
		return {position for position, key in enumerate(keys) if getattr(self, key, True) is False}


def read(repository: KindsRepository) -> Kinds:
	"""Les genres que la base justifie ; une base injoignable les montre tous."""
	enough = Counts(EVENTS_FROM, SEQUENCES_FROM, BANKS_FROM)
	events, sequences, banks = read_or(enough, repository.counts, _("kinds of elements"))
	return Kinds(events >= EVENTS_FROM, sequences >= SEQUENCES_FROM, banks >= BANKS_FROM)
