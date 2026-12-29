"""Doublure en mémoire du port de la grille (machincast.shared.grid_repository), pour les tests de contrat et d'intégration."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime

from machincast.shared.grid import Event, Priority, Substitution, slots, spaced, substitute


class InMemoryGrid:
	"""Adaptateur en mémoire : des événements, par identifiant."""

	def __init__(self, events: Sequence[Event] = (), substitutions: Sequence[Substitution] = ()) -> None:
		self.events: dict[int, Event] = {}
		"""Tels qu'enregistrés ; une autre doublure peut y écrire (tests.doubles.event_sessions)."""
		self._substitutions = substitutions
		for event in events:
			self.events[event.id] = event

	def _stored(self) -> list[Event]:
		"""Les événements de la grille, supprimés compris, sans les secours, dans l'ordre des identifiants."""
		found = []
		for identifier in sorted(self.events):
			if self.events[identifier].priority is not Priority.FALLBACK:
				found.append(self.events[identifier])
		return spaced(found, self._substitutions)

	def grid(self) -> list[Event]:
		return substitute(self.own_events(), self._substitutions)

	def grid_with_deleted(self) -> list[Event]:
		return substitute(self._stored(), self._substitutions)

	def coming_grid(self, since: datetime) -> list[Event]:
		return self.grid()

	def own_events(self) -> list[Event]:
		return [event for event in self._stored() if event.deleted_at is None]

	def slots(self) -> dict[int, tuple[int, ...]]:
		return slots(self.own_events(), self._substitutions)

	def event(self, event_id: int) -> Event | None:
		if event_id not in self.events:
			return None
		return spaced([self.events[event_id]], self._substitutions)[0]
