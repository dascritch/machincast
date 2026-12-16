"""Les genres d'éléments que l'interface montre (https://github.com/dascritch/machincast/issues/898).

Une radio qui n'a aucune séquence, ou moins de deux événements ou de deux banques, n'a rien à y distinguer : ni colonne
dans les tableaux, ni ligne pour le sonore à l'antenne, ni entrée de menu qui s'appuie sur le genre. Le genre se montre
dès que la base le justifie ; une base illisible les montre tous.
"""

import logging
from collections.abc import Sequence
from dataclasses import dataclass

import psycopg
from psycopg.rows import TupleRow

from machincast.i18n import _
from machincast.interface.queries import kinds as queries

log = logging.getLogger(__name__)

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


def read(connection: psycopg.Connection[TupleRow]) -> Kinds:
	"""Les genres que la base justifie ; une base injoignable les montre tous."""
	try:
		events, sequences, banks = queries.counts(connection)
	except psycopg.Error as error:
		log.error(_("unreadable list of {plural}: {error}").format(plural=_("kinds of elements"), error=error))
		return Kinds()
	return Kinds(events >= EVENTS_FROM, sequences >= SEQUENCES_FROM, banks >= BANKS_FROM)
