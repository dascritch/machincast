"""Doublure en mémoire du port des sessions d'un événement (machincast.interface.event_sessions_repository), pour sa suite
de contrat et les scénarios du calendrier (https://github.com/dascritch/machincast/issues/1159).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import replace

from machincast.interface.sessions import Session
from machincast.plugins.repository import Unreachable
from tests.doubles.grid import InMemoryGrid


class InMemoryEventSessions:
	def __init__(self, grid: InMemoryGrid) -> None:
		self.grid = grid
		"""Les événements, dont les sessions se sautent et se copient."""
		self.error = ""
		"""Ce que répond une base injoignable ; vide, elle répond."""

	def skip(self, session: Session) -> None:
		self._reach()
		event = self.grid.events[session.event.id]
		self.grid.events[event.id] = replace(event, skipped_list=event.skipped_list | {session.start.date()})

	def reinstate(self, session: Session) -> None:
		self._reach()
		event = self.grid.events[session.event.id]
		self.grid.events[event.id] = replace(event, skipped_list=event.skipped_list - {session.start.date()})

	def schedule(self, session: Session, name: str) -> int:
		self._reach()
		copy = max(self.grid.events) + 1
		end = None
		if session.end is not None:
			end = session.end.astimezone()
		self.grid.events[copy] = replace(
			self.grid.events[session.event.id],
			id=copy,
			name=name,
			start=session.start.astimezone(),
			end=end,
			days=frozenset(),
			skipped_list=frozenset(),
		)
		return copy

	def name_taken(self, name: str) -> bool:
		self._reach()
		return any((event.name == name) and (event.deleted_at is None) for event in self.grid.events.values())

	@contextmanager
	def together(self) -> Iterator[None]:
		self._reach()
		before = dict(self.grid.events)
		try:
			yield
		except BaseException:
			self.grid.events = before
			raise

	def _reach(self) -> None:
		if self.error != "":
			raise Unreachable(self.error)
