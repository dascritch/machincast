"""Doublure en mémoire du port de l'ordonnanceur (machincast.player.schedule_repository), pour les tests de contrat et d'intégration.

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from __future__ import annotations

import copy
from collections.abc import Collection, Generator
from contextlib import contextmanager
from datetime import timedelta
from typing import TYPE_CHECKING, Any

from tests.doubles.grid import InMemoryGrid

if TYPE_CHECKING:
	from machincast.player.rundown import Item


class InMemoryRepository(InMemoryGrid):
	"""Adaptateur en mémoire : les données de la grille et des banques.

	Il simule la transaction avec copie et restauration d'état en cas d'exception (rollback).
	"""

	def __init__(self, marked: dict[int, str] | None = None) -> None:
		super().__init__()
		self.marked: dict[int, str] = {}
		if marked is not None:
			self.marked.update(marked)
		self._items: dict[int, list[Any]] = {}
		self._item_by_id: dict[int, Any] = {}
		self._sequence_names: dict[int, str] = {}
		self._deleted_sequences: set[int] = set()
		self._bank_names: dict[int, str] = {}
		self._event_public_names: dict[int, str] = {}
		self._event_properties: dict[int, dict[str, Any]] = {}
		self._bank_properties: dict[int, dict[str, Any]] = {}
		self._durations: dict[int, timedelta] = {}
		self._fingerprint: str = "initial"

	@contextmanager
	def transaction(self) -> Generator[None]:
		"""Une copie des données, rendue si le bloc lève une exception : l'annulation d'une transaction."""
		saved_marked = copy.deepcopy(self.marked)
		saved_events = copy.deepcopy(self._events)
		saved_items = copy.deepcopy(self._items)
		saved_item_by_id = copy.deepcopy(self._item_by_id)
		saved_seq = copy.deepcopy(self._sequence_names)
		saved_deleted = set(self._deleted_sequences)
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
			self._deleted_sequences = saved_deleted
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

	def items(self, event_id: int) -> list[Item]:
		return self._items.get(event_id, [])

	def item(self, item_id: int) -> Item | None:
		return self._item_by_id.get(item_id)

	def grid_fingerprint(self) -> str:
		return self._fingerprint

	def add_sequence(self, sequence_id: int, name: str, *, deleted: bool = False) -> None:
		"""Une séquence, supprimée ou non ; une séquence supprimée ne prend plus son nom."""
		self._sequence_names[sequence_id] = name
		if deleted:
			self._deleted_sequences.add(sequence_id)

	def name_taken(self, name: str, identifier: int | None) -> bool:
		return any(
			(other_name == name) and (other_id != identifier) and (other_id not in self._deleted_sequences)
			for other_id, other_name in self._sequence_names.items()
		)

	def sequence_name(self, sequence_id: int) -> str | None:
		return self._sequence_names.get(sequence_id)

	def sequence_and_bank_names(self, sequence_id: int, bank_id: int | None) -> tuple[str, str | None] | None:
		seq = self._sequence_names.get(sequence_id, str(sequence_id))
		bank = None
		if bank_id is not None:
			bank = self._bank_names.get(bank_id)
		return (seq, bank)

	def add_bank(
		self, bank: int, name: str, properties: dict[str, Any] | None = None, *, deleted: bool = False
	) -> None:
		"""Une banque ; supprimée, son nom ne la trouve plus."""
		if not deleted:
			self._bank_names[bank] = name
		self._bank_properties[bank] = (properties) or ({})

	def set_event_properties(self, event: int, properties: dict[str, Any]) -> None:
		self._event_properties[event] = properties

	def set_duration(self, sound: int, duration: timedelta) -> None:
		self._durations[sound] = duration

	def event_properties(self, event_id: int) -> dict[str, Any]:
		return self._event_properties.get(event_id, {})

	def bank_properties(self, bank_id: int) -> dict[str, Any]:
		return self._bank_properties.get(bank_id, {})

	def banks_named(self, names: Collection[str]) -> dict[str, int]:
		return {name: bank for bank, name in self._bank_names.items() if name in names}

	def sound_duration(self, sound: int) -> timedelta | None:
		return self._durations.get(sound)

	def event_public_name(self, event_id: int) -> str | None:
		return self._event_public_names.get(event_id)
