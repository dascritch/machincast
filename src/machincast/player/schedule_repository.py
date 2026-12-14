"""Port de l'ordonnanceur vers ses données (https://github.com/dascritch/machincast/issues/773).

L'ordonnanceur ne lit ses données que par un ScheduleRepository, limité aux besoins de chaque opération, et reçoit
des valeurs métier, jamais une ligne de base. Deux adaptateurs le réalisent, et la même suite de contrat
(tests/contrat) les vérifie :

- PostgresRepository (machincast.player.schedule_postgres), la base de production, et le défaut de l'ordonnanceur ;
- InMemoryRepository, ici, en mémoire : il ne touche à aucune base, et les tests métier tournent sans serveur.

Ce module n'importe ni psycopg ni la base : il se charge seul.
"""

from __future__ import annotations

import copy
from collections.abc import Generator
from contextlib import AbstractContextManager, contextmanager
from typing import TYPE_CHECKING, Any, Protocol

if TYPE_CHECKING:
	from machincast.player.rundown import Item
	from machincast.shared.grid import Event


class ScheduleRepository(Protocol):
	"""Ce dont l'ordonnanceur a besoin pour ses décisions. Un port s'étend opération par opération."""

	def transaction(self) -> AbstractContextManager[None]:
		"""Lectures cohérentes entre elles : un contexte, que l'adaptateur ouvre et ferme."""
		...

	def has_no_repeat(self, bank: int) -> str | None:
		"""Nom de la banque si elle est marquée « ne pas répéter » ; None si elle ne l'est pas, ou n'existe pas."""
		...

	def grid(self) -> list[Event]:
		"""La grille active des événements."""
		...

	def event(self, event_id: int) -> Event | None:
		"""Un événement par son identifiant."""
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


class InMemoryRepository:
	"""Adaptateur en mémoire : les données de la grille et des banques.

	Il simule la transaction avec copie et restauration d'état en cas d'exception (rollback).
	"""

	def __init__(self, marked: dict[int, str] | None = None) -> None:
		self.marked: dict[int, str] = {}
		if marked is not None:
			self.marked.update(marked)
		self._events: dict[int, Any] = {}
		self._items: dict[int, list[Any]] = {}
		self._item_by_id: dict[int, Any] = {}
		self._sequence_names: dict[int, str] = {}
		self._bank_names: dict[int, str] = {}
		self._event_public_names: dict[int, str] = {}
		self._fingerprint: str = "initial"

	@contextmanager
	def transaction(self) -> Generator[None]:
		"""Une copie des données, rendue si le bloc lève une exception : l'annulation d'une transaction."""
		saved_marked = copy.deepcopy(self.marked)
		saved_events = copy.deepcopy(self._events)
		saved_items = copy.deepcopy(self._items)
		saved_item_by_id = copy.deepcopy(self._item_by_id)
		saved_seq = copy.deepcopy(self._sequence_names)
		saved_bank = copy.deepcopy(self._bank_names)
		saved_pub = copy.deepcopy(self._event_public_names)
		saved_fp = self._fingerprint
		try:
			yield
		except Exception:
			self.marked = saved_marked
			self._events = saved_events
			self._items = saved_items
			self._item_by_id = saved_item_by_id
			self._sequence_names = saved_seq
			self._bank_names = saved_bank
			self._event_public_names = saved_pub
			self._fingerprint = saved_fp
			raise

	def add_event(self, event: Any, items: list[Any] | None = None, public_name: str | None = None) -> None:
		self._events[event.id] = event
		if public_name is not None:
			self._event_public_names[event.id] = public_name
		if items:
			self._items[event.id] = list(items)
			for it in items:
				self._item_by_id[it.id] = it
		self._fingerprint = f"fp_{len(self._events)}_{len(self._items)}"

	def has_no_repeat(self, bank: int) -> str | None:
		return self.marked.get(bank)

	def grid(self) -> list[Event]:
		return list(self._events.values())

	def event(self, event_id: int) -> Event | None:
		return self._events.get(event_id)

	def items(self, event_id: int) -> list[Item]:
		return self._items.get(event_id, [])

	def item(self, item_id: int) -> Item | None:
		return self._item_by_id.get(item_id)

	def grid_fingerprint(self) -> str:
		return self._fingerprint

	def sequence_name(self, sequence_id: int) -> str | None:
		return self._sequence_names.get(sequence_id)

	def sequence_and_bank_names(self, sequence_id: int, bank_id: int | None) -> tuple[str, str | None] | None:
		seq = self._sequence_names.get(sequence_id, str(sequence_id))
		bank = None
		if bank_id is not None:
			bank = self._bank_names.get(bank_id)
		return (seq, bank)

	def event_public_name(self, event_id: int) -> str | None:
		return self._event_public_names.get(event_id)
