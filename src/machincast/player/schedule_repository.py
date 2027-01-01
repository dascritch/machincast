"""Port de l'ordonnanceur vers ses données (https://github.com/dascritch/machincast/issues/773).

L'ordonnanceur ne lit ses données que par un ScheduleRepository, limité aux besoins de chaque opération, et reçoit
des valeurs métier, jamais une ligne de base. L'adaptateur PostgresRepository (machincast.player.schedule_postgres),
la base de production et le défaut de l'ordonnanceur, le réalise. La suite de contrat (tests/contrat) vérifie aussi le faux en mémoire, InMemoryRepository,
dans tests/doubles/schedule.py : il ne touche à aucune base, et les tests métier tournent sans serveur.

Ce module n'importe ni psycopg ni la base : il se charge seul.
"""

from __future__ import annotations

from collections.abc import Collection
from contextlib import AbstractContextManager
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Protocol

from machincast.shared.grid_repository import GridRepository
from machincast.shared.sequence_rules import SequenceNames

if TYPE_CHECKING:
	from machincast.player.sequences import Sequence


type PublicContext = tuple[
	str | None, str | None, str | None, str | None, bool | None, bool | None, bool | None, bool | None
]
"""Les noms publics de l'événement, de la séquence et de la banque, et le format général
(https://github.com/dascritch/machincast/issues/170), puis le masquage de l'événement, de la séquence, de la banque
et du sonore ; None pour ce qui n'existe pas."""


@dataclass(frozen=True)
class Item:
	"""Un élément de la liste d'un événement : un sonore, une banque ou une séquence."""

	id: int
	position: int
	sound: int | None
	bank: int | None
	sequence: int | None = None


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
		"""Nom interne de la séquence ; None si elle n'existe pas."""
		...

	def sequence(self, sequence_id: int) -> Sequence | None:
		"""La séquence et ses éléments, dans leur ordre ; None si elle n'existe pas."""
		...

	def sequence_of_item(self, item_id: int) -> int | None:
		"""La séquence de cet élément de séquence ; None s'il n'existe pas."""
		...

	def sequence_and_bank_names(self, sequence_id: int | None, bank_id: int | None) -> tuple[str | None, str | None]:
		"""Noms de la séquence et de la banque pour l'état et la publication ; None pour chacune si elle n'existe
		pas."""
		...

	def event_public_name(self, event_id: int) -> str | None:
		"""Nom public d'un événement pour les plugins."""
		...

	def present_sequence_name(self, sequence_id: int) -> str | None:
		"""Nom interne d'une séquence qui n'est pas supprimée ; None si elle l'est, ou n'existe pas."""
		...

	def bank_name(self, bank_id: int | None) -> str | None:
		"""Nom interne d'une banque qui n'est pas supprimée ; None si elle l'est, ou n'existe pas."""
		...

	def feed_stream(self, feed_id: int | None) -> tuple[str, int | None] | None:
		"""Le nom du feed et son plus ancien stream actif ; None si le feed n'existe pas."""
		...

	def sequence_names(self, sequence_id: int) -> tuple[str | None, str | None]:
		"""Les noms interne et public d'une séquence ; (None, None) si elle n'existe pas."""
		...

	def public_context(
		self, event_id: int | None, sequence_id: int | None, bank_id: int | None, sound_id: int | None
	) -> PublicContext:
		"""Ce qui décide du texte public d'un sonore pas encore joué."""
		...

	def event_properties(self, event_id: int) -> dict[str, Any]:
		"""La colonne properties d'un événement, pour les plugins (https://github.com/dascritch/machincast/issues/1155) ; vide s'il est absent."""
		...

	def bank_properties(self, bank_id: int) -> dict[str, Any]:
		"""La colonne properties d'une banque, pour les plugins ; vide si elle est absente."""
		...

	def banks_named(self, names: Collection[str]) -> dict[str, int]:
		"""L'identifiant de chaque banque de ce nom interne ; une banque absente ou supprimée n'y est pas."""
		...
