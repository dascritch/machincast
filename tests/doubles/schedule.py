"""Doublure en mémoire du port de l'ordonnanceur (machincast.player.schedule_repository), pour les tests de contrat et d'intégration.

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from __future__ import annotations

import copy
from collections.abc import Collection, Generator
from contextlib import contextmanager
from typing import Any

from machincast.player.schedule_repository import Item
from machincast.player.sequences import Sequence, SequenceItem
from tests.doubles.grid import InMemoryGrid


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
		self._sequence_items: dict[int, list[SequenceItem]] = {}
		self._sequence_of_item: dict[int, int] = {}
		self._deleted_sequences: set[int] = set()
		self._bank_names: dict[int, str] = {}
		self._deleted_banks: set[int] = set()
		self._feeds: dict[int, tuple[str, int | None]] = {}
		self._sequence_public_names: dict[int, str | None] = {}
		self._public_contexts: dict[
			tuple[int | None, int | None, int | None, int | None],
			tuple[str | None, str | None, str | None, bool | None, bool | None, bool | None, bool | None],
		] = {}
		self._event_public_names: dict[int, str] = {}
		self._event_properties: dict[int, dict[str, Any]] = {}
		self._bank_properties: dict[int, dict[str, Any]] = {}
		self._fingerprint: str = "initial"

	@contextmanager
	def transaction(self) -> Generator[None]:
		"""Une copie des données, rendue si le bloc lève une exception : l'annulation d'une transaction."""
		saved_marked = copy.deepcopy(self.marked)
		saved_events = dict(self._events)
		saved_items = copy.deepcopy(self._items)
		saved_item_by_id = copy.deepcopy(self._item_by_id)
		saved_seq = copy.deepcopy(self._sequence_names)
		saved_seq_items = copy.deepcopy(self._sequence_items)
		saved_item_sequence = dict(self._sequence_of_item)
		saved_deleted = set(self._deleted_sequences)
		saved_bank = copy.deepcopy(self._bank_names)
		saved_deleted_banks = set(self._deleted_banks)
		saved_feeds = copy.deepcopy(self._feeds)
		saved_seq_public = copy.deepcopy(self._sequence_public_names)
		saved_contexts = copy.deepcopy(self._public_contexts)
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
			self._sequence_items = saved_seq_items
			self._sequence_of_item = saved_item_sequence
			self._deleted_sequences = saved_deleted
			self._bank_names = saved_bank
			self._deleted_banks = saved_deleted_banks
			self._feeds = saved_feeds
			self._sequence_public_names = saved_seq_public
			self._public_contexts = saved_contexts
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
		return sorted(self._items.get(event_id, []), key=lambda item: item.position)

	def item(self, item_id: int) -> Item | None:
		return self._item_by_id.get(item_id)

	def grid_fingerprint(self) -> str:
		return self._fingerprint

	def add_bank(
		self, bank: int, name: str, properties: dict[str, Any] | None = None, *, deleted: bool = False
	) -> None:
		"""Une banque ; supprimée, son nom se lit encore, mais ne la trouve plus."""
		self._bank_names[bank] = name
		self._bank_properties[bank] = (properties) or ({})
		if deleted:
			self._deleted_banks.add(bank)

	def add_feed(self, feed: int, name: str, stream: int | None = None) -> None:
		"""Un feed, et le stream actif qui le suit, s'il y en a un."""
		self._feeds[feed] = (name, stream)

	def add_sequence(
		self, sequence_id: int, name: str, *, deleted: bool = False, public_name: str | None = None
	) -> None:
		"""Une séquence, supprimée ou non ; une séquence supprimée ne prend plus son nom de prise."""
		self._sequence_names[sequence_id] = name
		self._sequence_public_names[sequence_id] = public_name
		self._sequence_items.setdefault(sequence_id, [])
		if deleted:
			self._deleted_sequences.add(sequence_id)

	def set_public_context(
		self,
		event_id: int | None,
		sequence_id: int | None,
		bank_id: int | None,
		sound_id: int | None,
		value: tuple[str | None, str | None, str | None, bool | None, bool | None, bool | None, bool | None],
	) -> None:
		"""Le contexte public lu pour ce sonore placé dans cette séquence, cette banque et cet événement."""
		self._public_contexts[(event_id, sequence_id, bank_id, sound_id)] = value

	def add_sequence_item(self, sequence_id: int, item: SequenceItem) -> None:
		"""Un élément de séquence, dans l'ordre de sa position."""
		self._sequence_items.setdefault(sequence_id, []).append(item)
		self._sequence_of_item[item.id] = sequence_id

	def add_event_item(self, event_id: int, item: Item) -> None:
		"""Un élément dans la liste d'un événement."""
		self._items.setdefault(event_id, []).append(item)
		self._item_by_id[item.id] = item

	def name_taken(self, name: str, identifier: int | None) -> bool:
		return any(
			(other_name == name) and (other_id != identifier) and (other_id not in self._deleted_sequences)
			for other_id, other_name in self._sequence_names.items()
		)

	def sequence_name(self, sequence_id: int) -> str | None:
		return self._sequence_names.get(sequence_id)

	def sequence(self, sequence_id: int) -> Sequence | None:
		name = self._sequence_names.get(sequence_id)
		if name is None:
			return None
		items = sorted(self._sequence_items.get(sequence_id, []), key=lambda item: item.position)
		return Sequence(sequence_id, name, list(items))

	def sequence_of_item(self, item_id: int) -> int | None:
		return self._sequence_of_item.get(item_id)

	def sequence_and_bank_names(self, sequence_id: int | None, bank_id: int | None) -> tuple[str | None, str | None]:
		return (self._sequence_names.get(sequence_id), self._bank_names.get(bank_id))

	def set_event_properties(self, event: int, properties: dict[str, Any]) -> None:
		self._event_properties[event] = properties

	def event_properties(self, event_id: int) -> dict[str, Any]:
		return self._event_properties.get(event_id, {})

	def bank_properties(self, bank_id: int) -> dict[str, Any]:
		return self._bank_properties.get(bank_id, {})

	def banks_named(self, names: Collection[str]) -> dict[str, int]:
		kept = self._bank_names.keys() - self._deleted_banks
		return {self._bank_names[bank]: bank for bank in kept if self._bank_names[bank] in names}

	def event_public_name(self, event_id: int) -> str | None:
		return self._event_public_names.get(event_id)

	def present_sequence_name(self, sequence_id: int) -> str | None:
		if sequence_id in self._deleted_sequences:
			return None
		return self._sequence_names.get(sequence_id)

	def bank_name(self, bank_id: int | None) -> str | None:
		if (bank_id is None) or (bank_id in self._deleted_banks):
			return None
		return self._bank_names.get(bank_id)

	def feed_stream(self, feed_id: int | None) -> tuple[str, int | None] | None:
		return self._feeds.get(feed_id)

	def sequence_names(self, sequence_id: int) -> tuple[str | None, str | None]:
		return (self._sequence_names.get(sequence_id), self._sequence_public_names.get(sequence_id))

	def public_context(
		self, event_id: int | None, sequence_id: int | None, bank_id: int | None, sound_id: int | None
	) -> tuple[str | None, str | None, str | None, bool | None, bool | None, bool | None, bool | None]:
		return self._public_contexts.get(
			(event_id, sequence_id, bank_id, sound_id), (None, None, None, None, None, None, None)
		)
