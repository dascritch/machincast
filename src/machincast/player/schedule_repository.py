"""Port de l'ordonnanceur vers ses données (https://github.com/dascritch/machincast/issues/773).

L'ordonnanceur ne lit ses données que par un ScheduleRepository, limité aux besoins de chaque opération, et reçoit
des valeurs métier, jamais une ligne de base. L'adaptateur PostgresRepository (machincast.player.schedule_postgres),
la base de production et le défaut de l'ordonnanceur, le réalise. La suite de contrat (tests/contrat) vérifie aussi le faux en mémoire, InMemoryRepository,
dans tests/doubles/schedule.py : il ne touche à aucune base, et les tests métier tournent sans serveur.

Ce module n'importe ni psycopg ni la base : il se charge seul.
"""

from __future__ import annotations

from contextlib import AbstractContextManager
from typing import TYPE_CHECKING, Protocol

from machincast.shared.grid_repository import GridRepository
from machincast.shared.sequence_rules import SequenceNames

if TYPE_CHECKING:
	from machincast.player.rundown import Item


class ScheduleRepository(GridRepository, SequenceNames, Protocol):
	"""Ce dont l'ordonnanceur a besoin pour ses décisions. Un port s'étend opération par opération.

	name_taken vient du Protocole SequenceNames de machincast.shared.sequence_rules, que la règle du nom de la fiche
	d'une séquence utilise (https://github.com/dascritch/machincast/issues/775) : une seule déclaration, pour les deux. De
	même, la grille et ses événements viennent de GridRepository, que tous les binaires partagent
	(https://github.com/dascritch/machincast/issues/1014).
	"""

	def transaction(self) -> AbstractContextManager[None]:
		"""Lectures cohérentes entre elles : un contexte, que l'adaptateur ouvre et ferme."""
		...

	def has_no_repeat(self, bank: int) -> str | None:
		"""Nom de la banque si elle est marquée « ne pas répéter » ; None si elle ne l'est pas, ou n'existe pas."""
		...

	def items(self, event_id: int) -> list[Item]:
		"""Les éléments de la liste d'un événement."""
		...

	def item(self, item_id: int) -> Item | None:
		"""Un élément de liste par son identifiant."""
		...

	def grid_fingerprint(self) -> str:
		"""Empreinte de la grille pour détecter un changement."""
		...

	def sequence_name(self, sequence_id: int) -> str | None:
		"""Nom interne de la séquence."""
		...

	def sequence_and_bank_names(self, sequence_id: int, bank_id: int | None) -> tuple[str, str | None] | None:
		"""Noms de la séquence et de la banque pour l'état et la publication."""
		...

	def event_public_name(self, event_id: int) -> str | None:
		"""Nom public d'un événement pour les plugins."""
		...
