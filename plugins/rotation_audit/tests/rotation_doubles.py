"""Doublure en mémoire du port de l'audit des rotations (machincast_rotation_audit.rotations_repository), pour tester
l'avertissement et la fenêtre du plugin sans PostgreSQL (https://github.com/dascritch/machincast/issues/918)."""

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import replace

from machincast_rotation_audit.estimate import Bank, Event, PlayList, Slot, Target
from machincast_rotation_audit.rotations_repository import RotationsRepository

from machincast.plugins.repository import Unreachable


class InMemoryRotations:
	"""Des banques, et des événements qui ont une liste ; d'abord sans choix ni rotation visée."""

	def __init__(self) -> None:
		self.banks: dict[int, Bank] = {}
		self._events: list[tuple[bool, Event, list[Slot]]] = []
		self._chosen: int | None = None
		self._targets: dict[int, Target] = {}

	def add_bank(self, name: str, titles: int, duration: float | None) -> int:
		"""Une banque de ce nombre de titres jouables, tous de cette durée."""
		identifier = len(self.banks) + 1
		self.banks[identifier] = Bank(identifier, name, titles, duration)
		return identifier

	def add_event(self, name: str, slots: list[Slot], *, background: bool) -> int:
		"""Un événement et sa liste, où la durée d'une banque ne compte pas : elle vient de ses titres."""
		event = Event(len(self._events) + 1, name)
		self._events.append((background, event, slots))
		return event.identifier

	def clear_events(self) -> None:
		self._events = []

	def events(self) -> list[Event]:
		found = sorted(self._events, key=lambda added: (not added[0], added[1].name))
		return [event for _background, event, _slots in found]

	def chosen(self) -> int | None:
		return self._chosen

	def play_list(self, event: int) -> PlayList:
		slots = []
		for slot in self._events[event - 1][2]:
			if slot.bank is None:
				slots.append(slot)
			else:
				slots.append(replace(slot, duration=self.banks[slot.bank].duration))
		identifiers = {slot.bank for slot in slots}
		banks = [bank for bank in self.banks.values() if bank.identifier in identifiers]
		return PlayList(slots, sorted(banks, key=lambda bank: bank.name))

	def targets(self) -> dict[int, Target]:
		return dict(self._targets)

	def save(self, event: int | None, targets: dict[int, Target | None]) -> None:
		if event is not None:
			self._chosen = event
		for bank, target in targets.items():
			self._targets.pop(bank, None)
			if target is not None:
				self._targets[bank] = target

	@contextmanager
	def opened(self) -> Iterator[RotationsRepository]:
		"""Le dépôt, comme l'ouvre le cœur (machincast.plugins.repository)."""
		yield self


@contextmanager
def unreachable() -> Iterator[RotationsRepository]:
	"""Une base qui ne répond pas."""
	raise Unreachable("connexion refusée")
	yield
